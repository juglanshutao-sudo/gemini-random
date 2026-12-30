#!/usr/bin/env python3
"""Caddyfile Security & TLS Policy Linter (V3).

Checks 7 Caddyfile security rules with brace-block awareness:
- CAD-001: 'auto_https off' or 'auto_https disable_redirects'
- CAD-002: Admin API bound to non-loopback address (0.0.0.0, :2019, [::]:2019, LAN IP)
- CAD-003: Reverse proxy transport 'tls_insecure_skip_verify' (multiline or inline)
- CAD-004: Plaintext 'http://' site block without 'redir https://' inside its block
- CAD-005: Exposed 'file_server browse' directory listing
- CAD-006: Missing effective HSTS (max-age > 0) or X-Content-Type-Options header
- CAD-007: Global 'debug' mode enabled in production Caddyfile
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def strip_comment(raw: str) -> str:
    out = []
    in_q = None
    for i, ch in enumerate(raw):
        if in_q:
            out.append(ch)
            if ch == in_q:
                in_q = None
        else:
            if ch in ('"', "'", "`"):
                in_q = ch
                out.append(ch)
            elif ch == "#" and (i == 0 or raw[i - 1].isspace()):
                break
            else:
                out.append(ch)
    return "".join(out).strip()


def lint_caddyfile(text: str) -> list[dict]:
    findings: list[dict] = []
    has_hsts = False
    has_nosniff = False
    depth = 0
    in_http_site = False
    http_site_line = 0
    http_site_has_redir = False

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = strip_comment(raw)
        if not line:
            continue
        cl = line.lower()

        if depth == 0 and re.match(r"^http://\S+", cl):
            in_http_site = True
            http_site_line = lineno
            http_site_has_redir = "redir" in cl and "https://" in cl
            if "{" not in cl:
                if not http_site_has_redir:
                    findings.append({
                        "rule": "CAD-004", "severity": "HIGH", "line": lineno,
                        "message": "Plaintext http:// site block without HTTPS redirect.",
                    })
                in_http_site = False

        if in_http_site and re.search(r"\bredir\s+https://", cl):
            http_site_has_redir = True

        if re.search(r"\bauto_https\s+(off|disable_redirects)\b", cl):
            findings.append({
                "rule": "CAD-001", "severity": "CRITICAL", "line": lineno,
                "message": "Automatic HTTPS disabled or redirects suppressed ('auto_https').",
            })

        m_adm = re.match(r"^admin\s+(\S+)", cl)
        if m_adm:
            addr = m_adm.group(1)
            if addr not in ("off", "localhost:2019") and not addr.startswith(("127.0.0.1:", "[::1]:", "unix/")):
                findings.append({
                    "rule": "CAD-002", "severity": "CRITICAL", "line": lineno,
                    "message": f"Caddy admin API exposed on non-loopback address '{addr}'.",
                })

        if re.search(r"\btls_insecure_skip_verify\b", cl):
            findings.append({
                "rule": "CAD-003", "severity": "HIGH", "line": lineno,
                "message": "Upstream TLS certificate verification disabled ('tls_insecure_skip_verify').",
            })

        if re.search(r"\bfile_server\b.*\bbrowse\b", cl):
            findings.append({
                "rule": "CAD-005", "severity": "MEDIUM", "line": lineno,
                "message": "Directory listing enabled via 'file_server browse'.",
            })

        if re.match(r"^debug\s*$", cl):
            findings.append({
                "rule": "CAD-007", "severity": "LOW", "line": lineno,
                "message": "Global 'debug' logging enabled; remove before production deployment.",
            })

        if "strict-transport-security" in cl:
            m_age = re.search(r"max-age\s*=\s*(\d+)", cl)
            if m_age and int(m_age.group(1)) > 0:
                has_hsts = True
        if "x-content-type-options" in cl and "nosniff" in cl:
            has_nosniff = True

        depth += line.count("{") - line.count("}")
        if depth < 0:
            depth = 0
        if in_http_site and depth == 0:
            if not http_site_has_redir:
                findings.append({
                    "rule": "CAD-004", "severity": "HIGH", "line": http_site_line,
                    "message": "Plaintext http:// site block without HTTPS redirect.",
                })
            in_http_site = False

    if not (has_hsts and has_nosniff):
        findings.append({
            "rule": "CAD-006", "severity": "MEDIUM", "line": 1,
            "message": "Missing effective HSTS (max-age > 0) and/or X-Content-Type-Options: nosniff header.",
        })

    return sorted(findings, key=lambda x: (x["line"], x["rule"]))


def self_test() -> int:
    bad_caddy = """
{
    auto_https off
    admin 0.0.0.0:2019
    debug
}
http://example.com {
    header Strict-Transport-Security "max-age=0"
    file_server browse
    reverse_proxy https://backend:8443 {
        transport http { tls_insecure_skip_verify }
    }
}
"""
    good_caddy = """
{
    admin localhost:2019
}
http://example.com {
    redir https://{host}{uri} permanent
}
example.com {
    header {
        Strict-Transport-Security "max-age=31536000; includeSubDomains"
        X-Content-Type-Options "nosniff"
        Content-Security-Policy "default-src 'self' #anchor"
    }
    reverse_proxy https://backend:8443
}
"""
    bad_rules = {f["rule"] for f in lint_caddyfile(bad_caddy)}
    expected = {"CAD-001", "CAD-002", "CAD-003", "CAD-004", "CAD-005", "CAD-006", "CAD-007"}
    assert bad_rules == expected, f"Expected {expected}, got {bad_rules}"
    good_findings = lint_caddyfile(good_caddy)
    assert good_findings == [], f"Expected 0 findings on hardened Caddyfile, got {good_findings}"
    print("caddyfile_sec_lint self-test: 2/2 PASS (all 7 rules + multiline http redir + HSTS max-age>0 verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Caddyfile security & TLS policy linter")
    ap.add_argument("file", nargs="?", help="Path to Caddyfile")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.print_help()
        return 2
    findings = lint_caddyfile(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"file": args.file, "findings_count": len(findings), "findings": findings}, indent=2))
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
