#!/usr/bin/env python3
"""
P07: json-schema-breaking-diff — JSON Schema / OpenAPI payload breaking-change detector.
Addresses real issues: request vs response directionality, $ref sibling keywords (oasdiff#1361),
circular $ref cycle guard, allOf flattening, enum/required/default semantics (oasdiff#555, openapi-diff#303),
and automated SemVer verdict (MAJOR / MINOR / PATCH).
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Set


@dataclass
class Change:
    path: str
    kind: str
    severity: str  # "BREAKING" | "NON_BREAKING" | "INFO"
    detail: str


def resolve_ref(root: Dict[str, Any], node: Any, seen: Optional[Set[str]] = None) -> Dict[str, Any]:
    """Resolve local JSON pointer $ref while preserving sibling keywords (JSON Schema 2020-12 / OAS 3.1)."""
    if not isinstance(node, dict):
        return {}
    if "$ref" not in node:
        return node
    ref = node["$ref"]
    seen = set(seen or set())
    if ref in seen or not isinstance(ref, str) or not ref.startswith("#/"):
        return {k: v for k, v in node.items() if k != "$ref"}
    seen.add(ref)
    target: Any = root
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(target, dict) and part in target:
            target = target[part]
        else:
            target = {}
            break
    resolved = resolve_ref(root, target, seen) if isinstance(target, dict) else {}
    # Merge sibling keywords on top of resolved ref target
    merged = dict(resolved)
    for k, v in node.items():
        if k != "$ref":
            merged[k] = v
    return merged


def flatten_allof(root: Dict[str, Any], schema: Dict[str, Any], seen: Optional[Set[str]] = None) -> Dict[str, Any]:
    seen_next = set(seen or set())
    if isinstance(schema, dict) and isinstance(schema.get("$ref"), str):
        if schema["$ref"] in seen_next:
            return {k: v for k, v in schema.items() if k != "$ref"}
        seen_next.add(schema["$ref"])
    s = resolve_ref(root, schema, seen)
    if "allOf" not in s or not isinstance(s["allOf"], list):
        return s
    merged: Dict[str, Any] = {k: v for k, v in s.items() if k != "allOf"}
    props = dict(merged.get("properties", {}))
    req = set(merged.get("required", []))
    for sub in s["allOf"]:
        fs = flatten_allof(root, sub, seen_next)
        for k, v in fs.items():
            if k == "properties" and isinstance(v, dict):
                props.update(v)
            elif k == "required" and isinstance(v, list):
                req.update(v)
            elif k not in merged:
                merged[k] = v
    if props:
        merged["properties"] = props
    if req:
        merged["required"] = sorted(req)
    return merged


def diff_schemas(
    old_root: Dict[str, Any],
    new_root: Dict[str, Any],
    mode: str = "request",  # "request" (producer/writer) | "response" (consumer/reader)
    strict_enum: bool = False,
) -> Dict[str, Any]:
    changes: List[Change] = []

    def walk(old_node: Dict[str, Any], new_node: Dict[str, Any], path: str, depth: int = 0) -> None:
        if depth > 25:
            return
        o = flatten_allof(old_root, old_node)
        n = flatten_allof(new_root, new_node)

        # Type check
        ot, nt = o.get("type"), n.get("type")
        if ot != nt:
            o_types = set(ot) if isinstance(ot, list) else ({ot} if ot else set())
            n_types = set(nt) if isinstance(nt, list) else ({nt} if nt else set())
            removed_t = o_types - n_types
            added_t = n_types - o_types
            if mode == "request":
                if removed_t:
                    changes.append(Change(path, "type_narrowed", "BREAKING", f"Removed accepted type(s): {sorted(removed_t)}"))
                if added_t:
                    changes.append(Change(path, "type_widened", "NON_BREAKING", f"Added accepted type(s): {sorted(added_t)}"))
            else:
                if added_t:
                    changes.append(Change(path, "response_type_widened", "BREAKING", f"Response may now return new type(s): {sorted(added_t)}"))
                if removed_t:
                    changes.append(Change(path, "response_type_narrowed", "NON_BREAKING", f"Response no longer returns type(s): {sorted(removed_t)}"))

        # Enum check
        if "enum" in o or "enum" in n:
            oe = set(json.dumps(v, sort_keys=True) for v in o.get("enum", []))
            ne = set(json.dumps(v, sort_keys=True) for v in n.get("enum", []))
            if "enum" in o and "enum" not in n:
                sev = "BREAKING" if mode == "response" else "NON_BREAKING"
                changes.append(Change(path, "enum_removed", sev, "Enum constraint removed"))
            elif "enum" not in o and "enum" in n:
                sev = "BREAKING" if mode == "request" else "NON_BREAKING"
                changes.append(Change(path, "enum_added", sev, "New enum constraint restricts values"))
            else:
                rem_e = sorted(oe - ne)
                add_e = sorted(ne - oe)
                if rem_e:
                    sev = "BREAKING" if mode == "request" else "NON_BREAKING"
                    changes.append(Change(path, "enum_value_removed", sev, f"Removed enum values: {rem_e}"))
                if add_e:
                    sev = "BREAKING" if (mode == "response" and strict_enum) else "NON_BREAKING"
                    changes.append(Change(path, "enum_value_added", sev, f"Added enum values: {add_e}"))

        # Numeric & string bounds
        for kw, tighten_up in [("minimum", True), ("minLength", True), ("minItems", True), ("maximum", False), ("maxLength", False), ("maxItems", False)]:
            ov, nv = o.get(kw), n.get(kw)
            if ov is not None and nv is not None and ov != nv:
                tightened = (nv > ov) if tighten_up else (nv < ov)
                sev = "BREAKING" if (tightened and mode == "request") or ((not tightened) and mode == "response") else "NON_BREAKING"
                changes.append(Change(path, f"{kw}_changed", sev, f"{kw} changed from {ov} to {nv}"))

        # Lifecycle metadata ($ref sibling aware: deprecated / x-sunset)
        for meta in ("deprecated", "x-sunset"):
            if o.get(meta) != n.get(meta) and n.get(meta) is not None:
                changes.append(Change(path, f"{meta}_updated", "INFO", f"{meta} set to {n.get(meta)}"))

        # Object properties & required
        o_props = o.get("properties", {}) if isinstance(o.get("properties"), dict) else {}
        n_props = n.get("properties", {}) if isinstance(n.get("properties"), dict) else {}
        o_req = set(o.get("required", []))
        n_req = set(n.get("required", []))

        for prop in sorted(set(o_props) - set(n_props)):
            sev = "BREAKING" if (mode == "response" or prop in o_req) else "NON_BREAKING"
            changes.append(Change(f"{path}.{prop}", "property_removed", sev, f"Property '{prop}' removed"))

        for prop in sorted(set(n_props) - set(o_props)):
            is_req = prop in n_req
            has_default = "default" in resolve_ref(new_root, n_props[prop])
            if is_req and mode == "request" and not has_default:
                changes.append(Change(f"{path}.{prop}", "required_property_added", "BREAKING", f"New required property '{prop}' without default"))
            else:
                changes.append(Change(f"{path}.{prop}", "property_added", "NON_BREAKING", f"Added property '{prop}' (required={is_req}, has_default={has_default})"))

        for prop in sorted(set(o_props) & set(n_props)):
            if prop not in o_req and prop in n_req:
                has_default = "default" in resolve_ref(new_root, n_props[prop])
                sev = "BREAKING" if (mode == "request" and not has_default) else "NON_BREAKING"
                changes.append(Change(f"{path}.{prop}", "became_required", sev, f"Property '{prop}' became required (has_default={has_default})"))
            elif prop in o_req and prop not in n_req:
                sev = "BREAKING" if mode == "response" else "NON_BREAKING"
                changes.append(Change(f"{path}.{prop}", "became_optional", sev, f"Property '{prop}' became optional"))
            walk(o_props[prop], n_props[prop], f"{path}.{prop}", depth + 1)

        # Array items
        if isinstance(o.get("items"), dict) and isinstance(n.get("items"), dict):
            walk(o["items"], n["items"], f"{path}[]", depth + 1)

    walk(old_root, new_root, "$")
    breaking = [c for c in changes if c.severity == "BREAKING"]
    non_breaking = [c for c in changes if c.severity == "NON_BREAKING"]
    if breaking:
        verdict = "MAJOR"
    elif non_breaking:
        verdict = "MINOR"
    else:
        verdict = "PATCH"

    return {
        "mode": mode,
        "strict_enum": strict_enum,
        "semver_verdict": verdict,
        "breaking_count": len(breaking),
        "non_breaking_count": len(non_breaking),
        "changes": [asdict(c) for c in changes],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="JSON Schema / OpenAPI breaking-change diff detector")
    parser.add_argument("old_schema", type=Path)
    parser.add_argument("new_schema", type=Path)
    parser.add_argument("--mode", choices=["request", "response"], default="request")
    parser.add_argument("--strict-enum", action="store_true")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    old_doc = json.loads(args.old_schema.read_text(encoding="utf-8"))
    new_doc = json.loads(args.new_schema.read_text(encoding="utf-8"))
    rep = diff_schemas(old_doc, new_doc, mode=args.mode, strict_enum=args.strict_enum)

    if args.format == "json":
        print(json.dumps(rep, indent=2))
    else:
        print(f"SemVer Verdict: {rep['semver_verdict']} (mode={rep['mode']}, breaking={rep['breaking_count']}, non_breaking={rep['non_breaking_count']})")
        for c in rep["changes"]:
            print(f"  [{c['severity']:<12}] {c['path']} ({c['kind']}): {c['detail']}")
    return 1 if rep["breaking_count"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
