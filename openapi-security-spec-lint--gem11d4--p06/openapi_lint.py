#!/usr/bin/env python3
"""Offline OpenAPI 3.x Security & OWASP API Top 10 Spec Linter CLI (V3)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

HTTP_METHODS = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}
PUBLIC_EXEMPT_PATHS = {"/health", "/healthz", "/ready", "/readyz", "/metrics"}


def _is_loopback_http(url: str) -> bool:
    p = urlparse(url.strip().lower())
    return p.scheme == "http" and p.hostname in ("localhost", "127.0.0.1", "::1")


def _check_schema_open(sch: Any, loc: str, findings: list[dict[str, Any]]) -> None:
    if not isinstance(sch, dict):
        return
    is_obj = sch.get("type") == "object" or "properties" in sch or "additionalProperties" in sch
    if is_obj:
        ap = sch.get("additionalProperties", True)
        if ap is True or (not sch.get("properties") and ap is not False):
            findings.append({"rule": "OAS005", "severity": "MEDIUM", "loc": loc, "msg": "Object schema permits arbitrary extra properties (set additionalProperties: false to prevent mass assignment)."})


def audit_openapi(spec: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    if not isinstance(spec, dict) or not str(spec.get("openapi", "")).startswith("3."):
        return [{"rule": "OAS000", "severity": "HIGH", "loc": "root", "msg": "Spec missing valid OpenAPI 3.x 'openapi' version field."}]

    # OAS002: Plaintext http:// server URLs (with strict urlparse hostname boundary + variable defaults)
    servers = spec.get("servers") or []
    has_http_server = False
    for idx, srv in enumerate(servers):
        if not isinstance(srv, dict):
            continue
        url = str(srv.get("url", "")).strip()
        # Expand {var} defaults if present
        for vname, vdef in (srv.get("variables") or {}).items():
            if isinstance(vdef, dict) and "default" in vdef:
                url = url.replace("{" + str(vname) + "}", str(vdef["default"]))
        if url.lower().startswith("http://") and not _is_loopback_http(url):
            has_http_server = True
            findings.append({"rule": "OAS002", "severity": "HIGH", "loc": f"servers[{idx}]", "msg": f"Plaintext HTTP server URL '{url}' exposes tokens in transit."})

    # Security schemes checks (OAS003, OAS006, OAS007)
    schemes = ((spec.get("components") or {}).get("securitySchemes") or {})
    for sname, sdef in schemes.items():
        if not isinstance(sdef, dict):
            continue
        stype = str(sdef.get("type", "")).lower()
        if stype == "apikey" and str(sdef.get("in", "")).lower() == "query":
            findings.append({"rule": "OAS003", "severity": "HIGH", "loc": f"components.securitySchemes.{sname}", "msg": "API key passed in query string leaks into proxy/CDN/browser logs."})
        if stype == "http" and str(sdef.get("scheme", "")).lower() == "basic":
            sev = "CRITICAL" if has_http_server else "MEDIUM"
            findings.append({"rule": "OAS006", "severity": sev, "loc": f"components.securitySchemes.{sname}", "msg": "HTTP Basic authentication sends static credentials on every request (prefer OAuth2/JWT + TLS)."})
        if stype == "oauth2":
            flows = sdef.get("flows") or {}
            if "implicit" in flows or "password" in flows:
                findings.append({"rule": "OAS007", "severity": "HIGH", "loc": f"components.securitySchemes.{sname}", "msg": "Deprecated OAuth2 implicit/password flow detected (use Authorization Code + PKCE)."})

    # Operation-level checks (OAS001, OAS004, inline OAS005)
    global_sec = spec.get("security")
    paths = spec.get("paths") or {}
    for pkey, pitem in paths.items():
        if not isinstance(pitem, dict):
            continue
        for method, op in pitem.items():
            ml = method.lower()
            if ml not in HTTP_METHODS or not isinstance(op, dict):
                continue
            loc = f"{method.upper()} {pkey}"
            if ml not in ("options", "head") and pkey.lower() not in PUBLIC_EXEMPT_PATHS:
                op_sec = op.get("security", global_sec)
                if not op_sec or (isinstance(op_sec, list) and any(s == {} for s in op_sec)):
                    findings.append({"rule": "OAS001", "severity": "CRITICAL", "loc": loc, "msg": "Endpoint allows unauthenticated access (no security requirement or empty '{}' override)."})
                resps = {str(k) for k in (op.get("responses") or {}).keys()}
                if "401" not in resps and "403" not in resps:
                    findings.append({"rule": "OAS004", "severity": "LOW", "loc": loc, "msg": "Operation omits 401/403 authorization error responses."})
                if "429" not in resps:
                    findings.append({"rule": "OAS004", "severity": "LOW", "loc": loc, "msg": "Operation omits 429 Too Many Requests rate-limit response (OWASP API4)."})
            # Inspect inline requestBody schemas
            rb = (op.get("requestBody") or {}).get("content") or {}
            for ctype, cdef in rb.items():
                if isinstance(cdef, dict) and "schema" in cdef:
                    _check_schema_open(cdef["schema"], f"{loc}.requestBody[{ctype}]", findings)

    # Component schema checks
    schemas = ((spec.get("components") or {}).get("schemas") or {})
    for sch_name, sch in schemas.items():
        _check_schema_open(sch, f"components.schemas.{sch_name}", findings)

    return findings


def self_test() -> int:
    bad_spec = {
        "openapi": "3.0.3",
        "servers": [{"url": "http://localhost.evil.com/v1"}],
        "components": {
            "securitySchemes": {
                "KeyQ": {"type": "apiKey", "in": "query", "name": "api_key"},
                "BasicAuth": {"type": "http", "scheme": "basic"},
                "LegacyOAuth": {"type": "oauth2", "flows": {"implicit": {"authorizationUrl": "https://a/b", "scopes": {}}}},
            },
            "schemas": {"UserPatch": {"properties": {"role": {"type": "string"}}}},
        },
        "paths": {"/users": {"post": {"requestBody": {"content": {"application/json": {"schema": {"additionalProperties": True}}}}, "responses": {"200": {"description": "ok"}}}}},
    }
    good_spec = {
        "openapi": "3.1.0",
        "servers": [{"url": "https://api.example.com/v1"}],
        "security": [{"BearerAuth": []}],
        "components": {
            "securitySchemes": {"BearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}},
            "schemas": {"User": {"type": "object", "properties": {"id": {"type": "string"}}, "additionalProperties": False}},
        },
        "paths": {
            "/health": {"get": {"responses": {"200": {"description": "ok"}}}},
            "/users": {"get": {"responses": {"200": {"description": "ok"}, "401": {"description": "unauth"}, "429": {"description": "rate limited"}}}},
        },
    }
    r_bad = {f["rule"] for f in audit_openapi(bad_spec)}
    r_good = audit_openapi(good_spec)
    assert {"OAS001", "OAS002", "OAS003", "OAS004", "OAS005", "OAS006", "OAS007"}.issubset(r_bad), f"Missing rules: {r_bad}"
    assert len(r_good) == 0, f"Unexpected findings on clean spec: {r_good}"
    print("openapi_lint self-test: 2/2 PASS (including localhost.evil.com, inline/typeless schemas, OAuth2 implicit)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline OpenAPI 3.x Security Linter")
    ap.add_argument("spec_file", nargs="?", help="Path to OpenAPI JSON file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.spec_file:
        ap.print_help()
        return 2
    try:
        data = json.loads(Path(args.spec_file).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    findings = audit_openapi(data)
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} ({f['loc']}): {f['msg']}")
        if not findings:
            print("OK: 0 findings.")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
