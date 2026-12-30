#!/usr/bin/env python3
"""Offline HTTP CORS Response Header & Origin-Reflection Security Auditor CLI (V3)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse


def parse_headers(text: str) -> dict[str, list[str]]:
    headers: dict[str, list[str]] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            if headers:
                break  # stop at blank line separating headers from body
            continue
        if line.upper().startswith("HTTP/") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        headers.setdefault(k.strip().lower(), []).append(v.strip())
    return headers


def _is_loopback_http(origin: str) -> bool:
    p = urlparse(origin.strip().lower())
    return p.scheme == "http" and p.hostname in ("localhost", "127.0.0.1", "::1")


def _norm_origin(origin: str) -> str:
    return origin.strip().rstrip("/").lower()


def audit_cors(header_text: str, request_origin: str | None = None) -> list[dict]:
    findings: list[dict] = []
    hdrs = parse_headers(header_text)
    acao_vals = hdrs.get("access-control-allow-origin", [])
    acac_vals = hdrs.get("access-control-allow-credentials", [])
    acam_vals = hdrs.get("access-control-allow-methods", [])
    acah_vals = hdrs.get("access-control-allow-headers", [])
    acma_vals = hdrs.get("access-control-max-age", [])
    vary_vals = hdrs.get("vary", [])

    if len(acao_vals) > 1:
        findings.append({"rule": "CORS007", "severity": "HIGH", "msg": f"Duplicate Access-Control-Allow-Origin headers ({len(acao_vals)}) cause browser rejection/ambiguity."})
    if not acao_vals:
        return findings

    creds = any(v.lower() == "true" for v in acac_vals)
    vary_tokens = {tok.strip().lower() for v in vary_vals for tok in v.split(",")}

    # Audit EVERY ACAO value so duplicates never mask a CRITICAL finding
    for acao in acao_vals:
        if acao == "*" and creds:
            findings.append({"rule": "CORS001", "severity": "CRITICAL", "msg": "Access-Control-Allow-Origin: * combined with Access-Control-Allow-Credentials: true is invalid/misconfigured."})
        elif acao == "*":
            findings.append({"rule": "CORS001", "severity": "MEDIUM", "msg": "Wildcard Access-Control-Allow-Origin: * permits any origin to read responses (ensure endpoint is strictly public)."})

        if acao.lower() == "null":
            sev = "CRITICAL" if creds else "HIGH"
            findings.append({"rule": "CORS002", "severity": sev, "msg": "Access-Control-Allow-Origin: null is exploitable from any sandboxed <iframe>."})

        if acao.lower().startswith("http://") and not _is_loopback_http(acao):
            sev = "CRITICAL" if creds else "HIGH"
            findings.append({"rule": "CORS003", "severity": sev, "msg": f"Non-TLS origin '{acao}' trusted in CORS policy (MITM downgrade risk)."})

        if request_origin and _norm_origin(acao) == _norm_origin(request_origin):
            sev = "CRITICAL" if creds else "HIGH"
            findings.append({"rule": "CORS004", "severity": sev, "msg": f"Server reflected attacker-supplied Origin '{request_origin}' verbatim."})

        if acao != "*" and "origin" not in vary_tokens:
            findings.append({"rule": "CORS005", "severity": "MEDIUM", "msg": "Specific Access-Control-Allow-Origin without 'Vary: Origin' risks CDN/proxy cache poisoning."})

    # Exact token check for wildcard methods/headers (avoids X-Foo-* false positive)
    meth_tokens = {tok.strip() for v in acam_vals for tok in v.split(",")}
    hdr_tokens = {tok.strip() for v in acah_vals for tok in v.split(",")}
    if "*" in meth_tokens and creds:
        findings.append({"rule": "CORS006", "severity": "HIGH", "msg": "Wildcard Access-Control-Allow-Methods: * is ignored when credentials=true."})
    if "*" in hdr_tokens and creds:
        findings.append({"rule": "CORS006", "severity": "HIGH", "msg": "Wildcard Access-Control-Allow-Headers: * does not cover Authorization when credentials=true."})
    for v in acma_vals:
        try:
            age = int(v)
            if age < -1:
                findings.append({"rule": "CORS006", "severity": "MEDIUM", "msg": f"Invalid negative Access-Control-Max-Age={age}."})
            elif age > 86400:
                findings.append({"rule": "CORS006", "severity": "LOW", "msg": f"Access-Control-Max-Age={age}s exceeds 24h."})
        except ValueError:
            findings.append({"rule": "CORS006", "severity": "MEDIUM", "msg": f"Non-integer Access-Control-Max-Age='{v}'."})

    return findings


def self_test() -> int:
    bad_bypass = """
    Access-Control-Allow-Origin: http://localhost.evil.com
    Access-Control-Allow-Origin: null
    Access-Control-Allow-Credentials: true
    Access-Control-Allow-Headers: *
    """
    good = """
    Access-Control-Allow-Origin: https://app.example.com
    Access-Control-Allow-Credentials: true
    Access-Control-Allow-Methods: GET, POST
    Access-Control-Allow-Headers: Content-Type, X-Custom-*
    Vary: Origin
    """
    r_bad = {f["rule"] for f in audit_cors(bad_bypass, request_origin="http://localhost.evil.com/")}
    r_good = audit_cors(good, request_origin="https://evil.example")
    assert {"CORS002", "CORS003", "CORS004", "CORS005", "CORS006", "CORS007"}.issubset(r_bad), f"Missing rules: {r_bad}"
    assert len(r_good) == 0, f"Unexpected findings on hardened CORS: {r_good}"
    print("cors_audit self-test: 2/2 PASS (including localhost.evil.com, duplicate ACAO, and X-Custom-* non-FP)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline HTTP CORS Header Security Auditor")
    ap.add_argument("header_file", nargs="?", help="Path to HTTP response headers text file")
    ap.add_argument("--request-origin", help="Simulate attacker Origin header to test reflection")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.header_file:
        ap.print_help()
        return 2
    try:
        text = Path(args.header_file).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    findings = audit_cors(text, request_origin=args.request_origin)
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']}: {f['msg']}")
        if not findings:
            print("OK: 0 findings.")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
