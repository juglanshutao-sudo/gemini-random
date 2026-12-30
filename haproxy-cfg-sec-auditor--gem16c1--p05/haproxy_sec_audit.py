#!/usr/bin/env python3
"""HAProxy Configuration Security Auditor (V3).

Checks 7 security hardening rules across global/defaults/frontend/listen/backend sections:
- HAP-001: Weak TLS protocol (ssl-min-ver SSLv3/TLSv1.0/TLSv1.1 or force-tlsv10/11)
- HAP-002: Stats endpoint enabled without 'stats auth' (with defaults inheritance)
- HAP-003: Missing 'global' chroot or non-root user/group drop
- HAP-004: Plaintext HTTP bind (:80/:8080) without HTTPS redirect (with defaults inheritance)
- HAP-005: Missing client/server/connect timeouts
- HAP-006: Backend server or default-server with 'ssl verify none'
- HAP-007: Stats Unix socket with overly permissive mode (644/664/666/755/777)
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def strip_comment(raw: str) -> str:
    """Strip unquoted, unescaped '#' comments while preserving values like 'p#ssword'."""
    out = []
    in_quote = None
    i = 0
    while i < len(raw):
        ch = raw[i]
        if ch == "\\" and i + 1 < len(raw):
            out.append(raw[i : i + 2])
            i += 2
            continue
        if in_quote:
            out.append(ch)
            if ch == in_quote:
                in_quote = None
        else:
            if ch in ("'", '"'):
                in_quote = ch
                out.append(ch)
            elif ch == "#" and (i == 0 or raw[i - 1].isspace()):
                break
            else:
                out.append(ch)
        i += 1
    return "".join(out).strip()


def audit_haproxy(text: str) -> list[dict]:
    findings: list[dict] = []
    has_global_user = False
    has_global_chroot = False
    has_timeout_client = False
    has_timeout_server = False
    has_timeout_connect = False

    defaults_stats_auth = False
    defaults_https_redir = False

    sections: list[dict] = []
    cur: dict | None = None

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = strip_comment(raw)
        if not line:
            continue
        cl = line.lower()

        m_sec = re.match(r"^(global|defaults|frontend|backend|listen)\b(.*)$", cl)
        if m_sec:
            kind = m_sec.group(1)
            cur = {
                "kind": kind,
                "header": line,
                "line": lineno,
                "stats_enabled": None,
                "stats_auth": defaults_stats_auth if kind in ("frontend", "listen", "backend") else False,
                "http_bind": None,
                "https_redir": defaults_https_redir if kind in ("frontend", "listen") else False,
            }
            sections.append(cur)
            continue

        if cur is None:
            continue
        kind = cur["kind"]

        if kind == "global":
            if re.match(r"^user\s+\S+", cl):
                has_global_user = True
            if re.match(r"^chroot\s+\S+", cl):
                has_global_chroot = True
            if re.search(r"stats\s+socket\b", cl) and re.search(r"\bmode\s+0?(644|664|666|755|777)\b", cl):
                findings.append({
                    "rule": "HAP-007", "severity": "HIGH", "line": lineno,
                    "message": "HAProxy admin stats socket uses overly permissive world-accessible mode.",
                })

        if re.search(r"\bssl-min-ver\s+(sslv3|tlsv1\.0|tlsv1\.1)\b", cl) or re.search(r"\bforce-(sslv3|tlsv10|tlsv11)\b", cl):
            findings.append({
                "rule": "HAP-001", "severity": "HIGH", "line": lineno,
                "message": "Weak TLS protocol allowed; enforce ssl-min-ver TLSv1.2 or TLSv1.3.",
            })

        if re.match(r"^timeout\s+client\b", cl):
            has_timeout_client = True
        if re.match(r"^timeout\s+server\b", cl):
            has_timeout_server = True
        if re.match(r"^timeout\s+connect\b", cl):
            has_timeout_connect = True

        if re.match(r"^stats\s+enable\b", cl):
            cur["stats_enabled"] = lineno
        if re.match(r"^stats\s+auth\s+\S+", cl):
            cur["stats_auth"] = True
            if kind == "defaults":
                defaults_stats_auth = True

        if re.match(r"^bind\s+.*:(80|8080)\b", cl) and "ssl" not in cl:
            cur["http_bind"] = lineno
        if re.search(r"(redirect\s+scheme\s+https|http-request\s+redirect\s+scheme\s+https)", cl):
            cur["https_redir"] = True
            if kind == "defaults":
                defaults_https_redir = True

        if re.match(r"^(server|default-server)\s+", cl) and re.search(r"\bverify\s+none\b", cl):
            findings.append({
                "rule": "HAP-006", "severity": "HIGH", "line": lineno,
                "message": "Backend server/default-server disables TLS certificate verification ('verify none').",
            })

    for sec in sections:
        if sec["stats_enabled"] is not None and not sec["stats_auth"]:
            findings.append({
                "rule": "HAP-002", "severity": "HIGH", "line": sec["stats_enabled"],
                "message": f"Stats UI enabled in '{sec['header']}' without 'stats auth' credentials.",
            })
        if sec["http_bind"] is not None and not sec["https_redir"]:
            findings.append({
                "rule": "HAP-004", "severity": "MEDIUM", "line": sec["http_bind"],
                "message": f"Plaintext HTTP bind in '{sec['header']}' without HTTPS redirect.",
            })

    global_line = next((s["line"] for s in sections if s["kind"] == "global"), 1)
    if not (has_global_user and has_global_chroot):
        findings.append({
            "rule": "HAP-003", "severity": "MEDIUM", "line": global_line,
            "message": "Global section missing privilege drop ('user' and/or 'chroot').",
        })
    if not (has_timeout_client and has_timeout_server and has_timeout_connect):
        findings.append({
            "rule": "HAP-005", "severity": "LOW", "line": global_line,
            "message": "Missing one or more required timeouts (timeout connect/client/server).",
        })

    return sorted(findings, key=lambda x: (x["line"], x["rule"]))


def self_test() -> int:
    bad_cfg = """
global
    stats socket /run/haproxy/admin.sock mode 666 level admin
    ssl-default-bind-options ssl-min-ver TLSv1.0

frontend web
    bind *:80
    stats enable

backend app
    default-server ssl verify none
    server s1 10.0.0.5:443 ssl verify none
"""
    good_cfg = """
global
    user haproxy
    chroot /var/lib/haproxy
    stats socket /run/haproxy/admin.sock mode 600 level admin
    ssl-default-bind-options ssl-min-ver TLSv1.2

defaults
    timeout connect 5s
    timeout client 30s
    timeout server 30s
    stats auth admin:p#ssword_with_hash

frontend web
    bind *:80
    http-request redirect scheme https code 301
    stats enable

backend app
    server s1 10.0.0.5:443 ssl verify required ca-file /etc/ssl/certs/ca.pem
"""
    bad_rules = {f["rule"] for f in audit_haproxy(bad_cfg)}
    expected = {"HAP-001", "HAP-002", "HAP-003", "HAP-004", "HAP-005", "HAP-006", "HAP-007"}
    assert bad_rules == expected, f"Expected {expected}, got {bad_rules}"
    good_findings = audit_haproxy(good_cfg)
    assert good_findings == [], f"Expected 0 findings on hardened cfg, got {good_findings}"
    print("haproxy_sec_audit self-test: 2/2 PASS (all 7 rules + defaults inheritance + hash-in-password verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="HAProxy configuration security auditor")
    ap.add_argument("file", nargs="?", help="Path to haproxy.cfg")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.print_help()
        return 2
    findings = audit_haproxy(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"file": args.file, "findings_count": len(findings), "findings": findings}, indent=2))
    return 1 if any(f["severity"] == "HIGH" for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
