#!/usr/bin/env python3
"""OpenAPI 3.x Breaking-Change Diff CLI (Batch 4 P06 - Category C)
Detects removed endpoints/methods, newly required parameters/requestBody fields (with $ref resolution),
removed response status codes, recursive nested response property removals/type drift, and enum narrowing.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Set


def _resolve_ref(spec: Dict[str, Any], obj: Any, seen: Set[str] | None = None) -> Any:
    if seen is None:
        seen = set()
    while isinstance(obj, dict) and "$ref" in obj:
        ref = obj["$ref"]
        if not isinstance(ref, str) or not ref.startswith("#/") or ref in seen:
            break
        seen.add(ref)
        cur: Any = spec
        ok = True
        for part in ref[2:].split("/"):
            part = part.replace("~1", "/").replace("~0", "~")
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                ok = False
                break
        if not ok:
            break
        obj = cur
    return obj


def _diff_response_schema(
    old_spec: Dict[str, Any],
    new_spec: Dict[str, Any],
    old_schema: Any,
    new_schema: Any,
    path: str,
    method: str,
    code: str,
    prefix: str,
    breaking: List[Dict[str, Any]],
    depth: int = 0,
) -> None:
    if depth > 12:
        return
    old_s = _resolve_ref(old_spec, old_schema)
    new_s = _resolve_ref(new_spec, new_schema)
    if not isinstance(old_s, dict) or not isinstance(new_s, dict):
        return

    ot, nt = old_s.get("type"), new_s.get("type")
    if prefix and ot and nt and ot != nt:
        breaking.append({
            "kind": "RESPONSE_TYPE_DRIFT",
            "path": path,
            "method": method,
            "status": code,
            "property": prefix,
            "before": ot,
            "after": nt,
        })
        return

    if prefix and "enum" in old_s and "enum" in new_s:
        removed_enums = sorted(set(old_s["enum"]) - set(new_s["enum"]))
        if removed_enums:
            breaking.append({
                "kind": "ENUM_NARROWED",
                "path": path,
                "method": method,
                "status": code,
                "property": prefix,
                "removed": removed_enums,
            })

    old_props = old_s.get("properties", {})
    new_props = new_s.get("properties", {})
    if isinstance(old_props, dict) and isinstance(new_props, dict):
        for prop, pdef in old_props.items():
            full_prop = f"{prefix}.{prop}" if prefix else prop
            if prop not in new_props:
                breaking.append({
                    "kind": "RESPONSE_PROP_REMOVED",
                    "path": path,
                    "method": method,
                    "status": code,
                    "property": full_prop,
                })
            else:
                _diff_response_schema(
                    old_spec, new_spec, pdef, new_props[prop],
                    path, method, code, full_prop, breaking, depth + 1,
                )

    if "items" in old_s and "items" in new_s:
        item_prefix = f"{prefix}[]" if prefix else "[]"
        _diff_response_schema(
            old_spec, new_spec, old_s["items"], new_s["items"],
            path, method, code, item_prefix, breaking, depth + 1,
        )


def _diff_request_body(
    old_spec: Dict[str, Any],
    new_spec: Dict[str, Any],
    old_op: Dict[str, Any],
    new_op: Dict[str, Any],
    path: str,
    method: str,
    breaking: List[Dict[str, Any]],
) -> None:
    old_rb = _resolve_ref(old_spec, old_op.get("requestBody", {})) if "requestBody" in old_op else {}
    new_rb = _resolve_ref(new_spec, new_op.get("requestBody", {})) if "requestBody" in new_op else {}
    if not isinstance(old_rb, dict):
        old_rb = {}
    if not isinstance(new_rb, dict):
        new_rb = {}

    if new_rb.get("required") and not old_rb.get("required"):
        breaking.append({"kind": "NEW_REQUIRED_REQUEST_BODY", "path": path, "method": method})

    old_req_s = old_rb.get("content", {}).get("application/json", {}).get("schema")
    new_req_s = new_rb.get("content", {}).get("application/json", {}).get("schema")
    if old_req_s and new_req_s:
        os_res = _resolve_ref(old_spec, old_req_s)
        ns_res = _resolve_ref(new_spec, new_req_s)
        if isinstance(os_res, dict) and isinstance(ns_res, dict):
            old_req_fields = set(os_res.get("required", []))
            new_req_fields = set(ns_res.get("required", []))
            for field in sorted(new_req_fields - old_req_fields):
                breaking.append({
                    "kind": "NEW_REQUIRED_REQUEST_FIELD",
                    "path": path,
                    "method": method,
                    "field": field,
                })


def diff_openapi(old: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, Any]:
    breaking: List[Dict[str, Any]] = []
    non_breaking: List[Dict[str, Any]] = []

    old_paths = old.get("paths", {})
    new_paths = new.get("paths", {})

    for path, old_methods in old_paths.items():
        if path not in new_paths:
            breaking.append({"kind": "PATH_REMOVED", "path": path})
            continue
        new_methods = new_paths[path]
        old_path_params = [_resolve_ref(old, p) for p in old_methods.get("parameters", [])]
        new_path_params = [_resolve_ref(new, p) for p in new_methods.get("parameters", [])]

        for method, old_op in old_methods.items():
            if method.lower() not in {"get", "post", "put", "patch", "delete", "head", "options"}:
                continue
            if method not in new_methods:
                breaking.append({"kind": "METHOD_REMOVED", "path": path, "method": method.upper()})
                continue
            new_op = new_methods[method]
            m_upper = method.upper()

            # Check newly required query/header/path/cookie parameters (including $ref and path-level)
            old_params = old_path_params + [_resolve_ref(old, p) for p in old_op.get("parameters", [])]
            new_params = new_path_params + [_resolve_ref(new, p) for p in new_op.get("parameters", [])]
            old_req_params = {
                (p.get("name"), p.get("in"))
                for p in old_params
                if isinstance(p, dict) and p.get("required")
            }
            for p in new_params:
                if not isinstance(p, dict):
                    continue
                key = (p.get("name"), p.get("in"))
                if p.get("required") and key not in old_req_params:
                    breaking.append({"kind": "NEW_REQUIRED_PARAM", "path": path, "method": m_upper, "param": p.get("name")})

            # Check requestBody newly required body or properties
            _diff_request_body(old, new, old_op, new_op, path, m_upper, breaking)

            # Check all response status codes (not just 200/201) + recursive nested schemas
            old_resps = old_op.get("responses", {})
            new_resps = new_op.get("responses", {})
            for code, old_resp_raw in old_resps.items():
                if code not in new_resps:
                    breaking.append({"kind": "RESPONSE_STATUS_REMOVED", "path": path, "method": m_upper, "status": str(code)})
                    continue
                old_resp = _resolve_ref(old, old_resp_raw)
                new_resp = _resolve_ref(new, new_resps[code])
                if not isinstance(old_resp, dict) or not isinstance(new_resp, dict):
                    continue
                old_r = old_resp.get("content", {}).get("application/json", {}).get("schema")
                new_r = new_resp.get("content", {}).get("application/json", {}).get("schema")
                if old_r and new_r:
                    _diff_response_schema(old, new, old_r, new_r, path, m_upper, str(code), "", breaking)

    for path in sorted(set(new_paths) - set(old_paths)):
        non_breaking.append({"kind": "PATH_ADDED", "path": path})

    return {
        "status": "FAIL" if breaking else "PASS",
        "breaking_count": len(breaking),
        "breaking_changes": breaking,
        "non_breaking_changes": non_breaking,
    }


def main(argv: List[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="OpenAPI 3.x Breaking-Change Diff")
    p.add_argument("old_spec")
    p.add_argument("new_spec")
    args = p.parse_args(argv)
    rep = diff_openapi(
        json.loads(Path(args.old_spec).read_text(encoding="utf-8")),
        json.loads(Path(args.new_spec).read_text(encoding="utf-8")),
    )
    print(json.dumps(rep, indent=2))
    return 2 if rep["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
