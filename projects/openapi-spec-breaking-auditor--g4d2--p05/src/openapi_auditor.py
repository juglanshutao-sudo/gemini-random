#!/usr/bin/env python3
"""OpenAPI 3.0/3.1 Breaking-Change & Security-Scheme Regression Auditor CLI (V2)."""
from __future__ import annotations
import argparse
import json
import pathlib
from typing import Any

HTTP_METHODS = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}


def _resolve_ref(spec: dict[str, Any], obj: Any, seen: set[str] | None = None) -> Any:
    if not isinstance(obj, dict) or "$ref" not in obj:
        return obj
    ref = obj["$ref"]
    if not isinstance(ref, str) or not ref.startswith("#/"):
        return obj
    seen = seen or set()
    if ref in seen:
        return obj
    seen.add(ref)
    cur: Any = spec
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return obj
    return _resolve_ref(spec, cur, seen)


def audit_single_spec(spec: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    components = spec.get("components")
    declared = set()
    if isinstance(components, dict) and isinstance(components.get("securitySchemes"), dict):
        declared = set(components["securitySchemes"].keys())

    for idx, srv in enumerate(spec.get("servers") or []):
        url = srv.get("url", "") if isinstance(srv, dict) else ""
        if url.startswith("http://") and "localhost" not in url and "127.0.0.1" not in url:
            findings.append({
                "rule": "SEC-HTTP-SERVER", "breaking_severity": "info",
                "security_impact": "weakens", "path": f"$.servers[{idx}].url",
                "message": f"Insecure plaintext HTTP server URL: {url}",
            })

    def check_sec_list(sec_list: Any, loc: str):
        if not isinstance(sec_list, list):
            return
        for idx, req in enumerate(sec_list):
            if not isinstance(req, dict):
                continue
            for scheme_name in req.keys():
                if scheme_name not in declared:
                    findings.append({
                        "rule": "SEC-UNDECLARED-SCHEME", "breaking_severity": "error",
                        "security_impact": "weakens", "path": f"{loc}[{idx}].{scheme_name}",
                        "message": f"Security requirement references undeclared scheme '{scheme_name}'",
                    })

    check_sec_list(spec.get("security"), "$.security")
    paths = spec.get("paths") or {}
    if isinstance(paths, dict):
        for pkey, pitem in paths.items():
            if not isinstance(pitem, dict):
                continue
            for method, op in pitem.items():
                if method.lower() in HTTP_METHODS and isinstance(op, dict):
                    check_sec_list(op.get("security"), f"$.paths['{pkey}'].{method}.security")
    return findings


def diff_specs(old: dict[str, Any], new: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    old_paths = old.get("paths") or {}
    new_paths = new.get("paths") or {}

    old_urls = {s.get("url", "") for s in (old.get("servers") or []) if isinstance(s, dict)}
    new_urls = {s.get("url", "") for s in (new.get("servers") or []) if isinstance(s, dict)}
    for u in sorted(new_urls - old_urls):
        if u.startswith("http://") and ("https://" + u[7:]) in old_urls:
            findings.append({
                "rule": "SEC-DOWNGRADE-HTTP", "breaking_severity": "info",
                "security_impact": "weakens", "path": "$.servers",
                "message": f"Server URL downgraded from HTTPS to HTTP: {u}",
            })

    old_schemes = (old.get("components") or {}).get("securitySchemes") or {}
    new_schemes = (new.get("components") or {}).get("securitySchemes") or {}
    for name, odef in old_schemes.items():
        if name not in new_schemes:
            findings.append({
                "rule": "BRK-SCHEME-REMOVED", "breaking_severity": "error",
                "security_impact": "weakens", "path": f"$.components.securitySchemes.{name}",
                "message": f"Security scheme '{name}' removed",
            })
            continue
        ndef = new_schemes[name]
        if odef.get("type") != ndef.get("type"):
            findings.append({
                "rule": "SEC-SCHEME-TYPE-CHANGED", "breaking_severity": "error",
                "security_impact": "weakens", "path": f"$.components.securitySchemes.{name}.type",
                "message": f"Security scheme '{name}' changed type {odef.get('type')} -> {ndef.get('type')}",
            })
        if odef.get("in") == "header" and ndef.get("in") == "query":
            findings.append({
                "rule": "SEC-APIKEY-HEADER-TO-QUERY", "breaking_severity": "error",
                "security_impact": "weakens", "path": f"$.components.securitySchemes.{name}.in",
                "message": f"API key '{name}' moved from header to query string",
            })

    for pkey, op_map in old_paths.items():
        if pkey not in new_paths:
            findings.append({
                "rule": "BRK-PATH-REMOVED", "breaking_severity": "error",
                "security_impact": "none", "path": f"$.paths['{pkey}']",
                "message": f"Endpoint path removed: {pkey}",
            })
            continue
        np_map = new_paths[pkey]
        old_path_params = op_map.get("parameters") or []
        new_path_params = np_map.get("parameters") or []
        for method, oop in op_map.items():
            if method.lower() not in HTTP_METHODS:
                continue
            if method not in np_map:
                findings.append({
                    "rule": "BRK-OP-REMOVED", "breaking_severity": "error",
                    "security_impact": "none", "path": f"$.paths['{pkey}'].{method}",
                    "message": f"Operation removed: {method.upper()} {pkey}",
                })
                continue
            nop = np_map[method]
            def index_params(spec_doc, plist):
                out = {}
                for raw_p in plist:
                    rp = _resolve_ref(spec_doc, raw_p)
                    if isinstance(rp, dict) and rp.get("name"):
                        out[(rp.get("name"), rp.get("in"))] = rp
                return out
            old_params = index_params(old, list(old_path_params) + list(oop.get("parameters") or []))
            new_params = index_params(new, list(new_path_params) + list(nop.get("parameters") or []))
            for key, np_obj in new_params.items():
                if np_obj.get("required") and (key not in old_params or not old_params[key].get("required")):
                    findings.append({
                        "rule": "BRK-NEW-REQUIRED-PARAM", "breaking_severity": "error",
                        "security_impact": "none", "path": f"$.paths['{pkey}'].{method}.parameters.{key[0]}",
                        "message": f"Added or tightened required parameter '{key[0]}' in {key[1]}",
                    })
            osec = oop["security"] if ("security" in oop and oop["security"] is not None) else (old.get("security") or [])
            nsec = nop["security"] if ("security" in nop and nop["security"] is not None) else (new.get("security") or [])
            if isinstance(osec, list) and isinstance(nsec, list):
                if osec and ({} not in osec) and ({} in nsec or nsec == []):
                    findings.append({
                        "rule": "SEC-ANONYMOUS-ADDED", "breaking_severity": "info",
                        "security_impact": "weakens", "path": f"$.paths['{pkey}'].{method}.security",
                        "message": f"Operation {method.upper()} {pkey} now permits anonymous access",
                    })
                for req_o in osec:
                    if not isinstance(req_o, dict): continue
                    for sname, oscopes in req_o.items():
                        for req_n in nsec:
                            if isinstance(req_n, dict) and sname in req_n:
                                removed_scopes = set(oscopes or []) - set(req_n[sname] or [])
                                if removed_scopes:
                                    findings.append({
                                        "rule": "SEC-SCOPES-REMOVED", "breaking_severity": "info",
                                        "security_impact": "weakens", "path": f"$.paths['{pkey}'].{method}.security.{sname}",
                                        "message": f"Removed required scopes {sorted(removed_scopes)} on scheme '{sname}'",
                                    })
    findings.extend(audit_single_spec(new))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OpenAPI 3.0/3.1 Breaking-Change & Security Auditor")
    parser.add_argument("old_spec")
    parser.add_argument("new_spec")
    parser.add_argument("--fail-on-security", action="store_true")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    old = json.loads(pathlib.Path(args.old_spec).read_text(encoding="utf-8"))
    new = json.loads(pathlib.Path(args.new_spec).read_text(encoding="utf-8"))
    findings = diff_specs(old, new)
    if args.as_json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['breaking_severity'].upper()}|sec:{f['security_impact']}] {f['rule']} {f['path']}: {f['message']}")
    if args.fail_on_security and any(f["security_impact"] == "weakens" for f in findings):
        return 2
    return 1 if any(f["breaking_severity"] == "error" for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
