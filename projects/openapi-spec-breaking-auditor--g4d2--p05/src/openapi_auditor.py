#!/usr/bin/env python3
"""OpenAPI 3.0/3.1 Breaking-Change & Security-Scheme Regression Auditor CLI."""
from __future__ import annotations
import argparse
import json
import pathlib
import sys
from typing import Any


HTTP_METHODS = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}


def audit_single_spec(spec: dict[str, Any]) -> list[dict[str, Any]]:
    """Audit a single OpenAPI spec for undeclared security schemes (root-anchored) & insecure servers."""
    findings: list[dict[str, Any]] = []
    # Anchor strictly to root $.components.securitySchemes (spectral#2771)
    components = spec.get("components")
    declared = set()
    if isinstance(components, dict) and isinstance(components.get("securitySchemes"), dict):
        declared = set(components["securitySchemes"].keys())

    # Check servers for plaintext HTTP
    for idx, srv in enumerate(spec.get("servers", []) or []):
        url = srv.get("url", "") if isinstance(srv, dict) else ""
        if url.startswith("http://") and "localhost" not in url and "127.0.0.1" not in url:
            findings.append({
                "rule": "SEC-HTTP-SERVER",
                "breaking_severity": "info",
                "security_impact": "weakens",
                "path": f"$.servers[{idx}].url",
                "message": f"Insecure plaintext HTTP server URL: {url}",
            })

    # Check root security requirements (redocly-cli#3611: allow {} anonymous, flag undeclared names)
    def check_sec_list(sec_list: Any, loc: str):
        if not isinstance(sec_list, list):
            return
        for idx, req in enumerate(sec_list):
            if not isinstance(req, dict):
                continue
            for scheme_name in req.keys():
                if scheme_name not in declared:
                    findings.append({
                        "rule": "SEC-UNDECLARED-SCHEME",
                        "breaking_severity": "error",
                        "security_impact": "weakens",
                        "path": f"{loc}[{idx}].{scheme_name}",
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
    """Compare old vs new OpenAPI specs separating client breaking_severity from security_impact (oasdiff#1325)."""
    findings: list[dict[str, Any]] = []
    old_paths = old.get("paths") or {}
    new_paths = new.get("paths") or {}

    # 1. Server scheme downgrade https -> http
    old_urls = {s.get("url", "") for s in (old.get("servers") or []) if isinstance(s, dict)}
    new_urls = {s.get("url", "") for s in (new.get("servers") or []) if isinstance(s, dict)}
    for u in sorted(new_urls - old_urls):
        if u.startswith("http://") and ("https://" + u[7:]) in old_urls:
            findings.append({
                "rule": "SEC-DOWNGRADE-HTTP",
                "breaking_severity": "info",
                "security_impact": "weakens",
                "path": "$.servers",
                "message": f"Server URL downgraded from HTTPS to HTTP: {u}",
            })

    # 2. Security scheme type / location changes (oasdiff#1284, #1325)
    old_schemes = (old.get("components") or {}).get("securitySchemes") or {}
    new_schemes = (new.get("components") or {}).get("securitySchemes") or {}
    for name, odef in old_schemes.items():
        if name not in new_schemes:
            findings.append({
                "rule": "BRK-SCHEME-REMOVED",
                "breaking_severity": "error",
                "security_impact": "weakens",
                "path": f"$.components.securitySchemes.{name}",
                "message": f"Security scheme '{name}' removed",
            })
            continue
        ndef = new_schemes[name]
        if odef.get("type") != ndef.get("type"):
            findings.append({
                "rule": "SEC-SCHEME-TYPE-CHANGED",
                "breaking_severity": "error",
                "security_impact": "weakens",
                "path": f"$.components.securitySchemes.{name}.type",
                "message": f"Security scheme '{name}' changed type {odef.get('type')} -> {ndef.get('type')}",
            })
        if odef.get("in") == "header" and ndef.get("in") == "query":
            findings.append({
                "rule": "SEC-APIKEY-HEADER-TO-QUERY",
                "breaking_severity": "error",
                "security_impact": "weakens",
                "path": f"$.components.securitySchemes.{name}.in",
                "message": f"API key '{name}' moved from header to query string (leaks in logs)",
            })

    # 3. Removed paths / operations & operation-level breaking + security changes
    for pkey, op_map in old_paths.items():
        if pkey not in new_paths:
            findings.append({
                "rule": "BRK-PATH-REMOVED",
                "breaking_severity": "error",
                "security_impact": "none",
                "path": f"$.paths['{pkey}']",
                "message": f"Endpoint path removed: {pkey}",
            })
            continue
        np_map = new_paths[pkey]
        for method, oop in op_map.items():
            if method.lower() not in HTTP_METHODS:
                continue
            if method not in np_map:
                findings.append({
                    "rule": "BRK-OP-REMOVED",
                    "breaking_severity": "error",
                    "security_impact": "none",
                    "path": f"$.paths['{pkey}'].{method}",
                    "message": f"Operation removed: {method.upper()} {pkey}",
                })
                continue
            nop = np_map[method]
            # Check new required query/header/path params
            old_params = {(p.get("name"), p.get("in")): p for p in (oop.get("parameters") or []) if isinstance(p, dict)}
            new_params = {(p.get("name"), p.get("in")): p for p in (nop.get("parameters") or []) if isinstance(p, dict)}
            for key, np_obj in new_params.items():
                if np_obj.get("required") and (key not in old_params or not old_params[key].get("required")):
                    findings.append({
                        "rule": "BRK-NEW-REQUIRED-PARAM",
                        "breaking_severity": "error",
                        "security_impact": "none",
                        "path": f"$.paths['{pkey}'].{method}.parameters.{key[0]}",
                        "message": f"Added or tightened required parameter '{key[0]}' in {key[1]}",
                    })
            # Check anonymous access introduced ({} added to security)
            osec = oop.get("security", old.get("security", []))
            nsec = nop.get("security", new.get("security", []))
            if osec and ({} not in osec) and ({} in nsec or nsec == []):
                findings.append({
                    "rule": "SEC-ANONYMOUS-ADDED",
                    "breaking_severity": "info",
                    "security_impact": "weakens",
                    "path": f"$.paths['{pkey}'].{method}.security",
                    "message": f"Operation {method.upper()} {pkey} now permits anonymous access",
                })
            # Check OAuth2 scopes removed
            for req_o in (osec or []):
                for sname, oscopes in req_o.items():
                    for req_n in (nsec or []):
                        if sname in req_n:
                            removed_scopes = set(oscopes or []) - set(req_n[sname] or [])
                            if removed_scopes:
                                findings.append({
                                    "rule": "SEC-SCOPES-REMOVED",
                                    "breaking_severity": "info",
                                    "security_impact": "weakens",
                                    "path": f"$.paths['{pkey}'].{method}.security.{sname}",
                                    "message": f"Removed required scopes {sorted(removed_scopes)} on scheme '{sname}'",
                                })
    findings.extend(audit_single_spec(new))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OpenAPI 3.0/3.1 Breaking-Change & Security Auditor")
    parser.add_argument("old_spec", help="Baseline OpenAPI JSON file")
    parser.add_argument("new_spec", help="Candidate OpenAPI JSON file")
    parser.add_argument("--fail-on-security", action="store_true", help="Exit 2 on security_impact=weakens")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    args = parser.parse_args(argv)
    old = json.loads(pathlib.Path(args.old_spec).read_text(encoding="utf-8"))
    new = json.loads(pathlib.Path(args.new_spec).read_text(encoding="utf-8"))
    findings = diff_specs(old, new)
    if args.as_json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['breaking_severity'].upper()}|sec:{f['security_impact']}] {f['rule']} {f['path']}: {f['message']}")
    has_breaking = any(f["breaking_severity"] == "error" for f in findings)
    has_sec = any(f["security_impact"] == "weakens" for f in findings)
    if args.fail_on_security and has_sec:
        return 2
    return 1 if has_breaking else 0


if __name__ == "__main__":
    raise SystemExit(main())
