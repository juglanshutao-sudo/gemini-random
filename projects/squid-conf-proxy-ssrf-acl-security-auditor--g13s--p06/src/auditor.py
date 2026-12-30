#!/usr/bin/env python3
"""Squid squid.conf Proxy SSRF & ACL Security Auditor CLI."""
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    file: str
    line: int
    directive: str
    remediation: str


def audit_squid_conf(text: str, filename: str = "squid.conf") -> List[Finding]:
    findings: List[Finding] = []
    lines: List[Tuple[int, str]] = []
    for idx, raw in enumerate(text.splitlines(), start=1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        lines.append((idx, s))

    acls = {}
    http_access_rules: List[Tuple[int, str]] = []
    has_deny_all = False
    has_safe_ports_deny = False
    has_connect_ssl_deny = False
    has_localhost_deny = False
    has_metadata_deny = False

    for ln, s in lines:
        parts = s.split()
        cmd = parts[0].lower()
        if cmd == "acl" and len(parts) >= 4:
            acls[parts[1]] = (ln, parts[2].lower(), " ".join(parts[3:]))
        elif cmd == "http_access" and len(parts) >= 3:
            http_access_rules.append((ln, s))
            low = s.lower()
            if re.match(r"^http_access\s+allow\s+all(\s|$)", low):
                findings.append(Finding("SQD-001", "CRITICAL", "Open proxy: http_access allow all",
                                        filename, ln, s, "Replace 'http_access allow all' with explicit allowlists and end with 'http_access deny all'."))
            if re.match(r"^http_access\s+deny\s+all(\s|$)", low):
                has_deny_all = True
            if "deny" in low and "!safe_ports" in low:
                has_safe_ports_deny = True
            if "deny" in low and "connect" in low and "!ssl_ports" in low:
                has_connect_ssl_deny = True
            if "deny" in low and ("to_localhost" in low or "to_linklocal" in low or "127.0.0.0" in low):
                has_localhost_deny = True
            if "deny" in low and ("metadata" in low or "169.254" in low or "to_linklocal" in low):
                has_metadata_deny = True
        elif cmd == "sslproxy_cert_error" and "allow" in s.lower() and "all" in s.lower():
            findings.append(Finding("SQD-006", "HIGH", "TLS certificate validation bypassed (sslproxy_cert_error allow all)",
                                    filename, ln, s, "Remove 'sslproxy_cert_error allow all' and enforce strict TLS validation."))
        elif cmd == "forwarded_for" and len(parts) >= 2 and parts[1].lower() == "on":
            findings.append(Finding("SQD-007", "LOW", "Client IP leaked via X-Forwarded-For (forwarded_for on)",
                                    filename, ln, s, "Set 'forwarded_for delete' or 'forwarded_for off' if anonymity is required."))
        elif cmd == "httpd_suppress_version_string" and len(parts) >= 2 and parts[1].lower() == "off":
            findings.append(Finding("SQD-008", "LOW", "Squid version exposed in error pages/headers",
                                    filename, ln, s, "Set 'httpd_suppress_version_string on'."))
        elif cmd in ("icp_access", "snmp_access", "htcp_access") and "allow" in s.lower() and "all" in s.lower():
            findings.append(Finding("SQD-009", "HIGH", f"Unrestricted {cmd} allow all",
                                    filename, ln, s, f"Restrict {cmd} to trusted peers or set '{cmd} deny all'."))
        elif cmd == "cachemgr_passwd" and len(parts) >= 2 and parts[1].lower() == "none":
            findings.append(Finding("SQD-010", "HIGH", "Unauthenticated Squid cache manager (cachemgr_passwd none)",
                                    filename, ln, s, "Set a strong password or 'cachemgr_passwd disable all'."))

    if not has_deny_all:
        findings.append(Finding("SQD-002", "HIGH", "Missing final 'http_access deny all' fail-closed rule",
                                filename, 0, "http_access", "Append 'http_access deny all' at the end of http_access rules."))
    if not has_safe_ports_deny:
        findings.append(Finding("SQD-003", "HIGH", "Missing 'http_access deny !Safe_ports' port restriction",
                                filename, 0, "http_access", "Add 'http_access deny !Safe_ports' before allow rules to block SSRF to arbitrary ports."))
    if not has_connect_ssl_deny:
        findings.append(Finding("SQD-004", "HIGH", "Missing 'http_access deny CONNECT !SSL_ports' tunnel restriction",
                                filename, 0, "http_access", "Add 'http_access deny CONNECT !SSL_ports' to prevent arbitrary TCP tunneling."))
    if not has_localhost_deny:
        findings.append(Finding("SQD-005", "HIGH", "Missing SSRF protection denying access to localhost/loopback",
                                filename, 0, "http_access", "Define 'acl to_localhost dst 127.0.0.0/8 0.0.0.0/32 ::1' and 'http_access deny to_localhost'."))
    if not has_metadata_deny:
        findings.append(Finding("SQD-011", "MEDIUM", "Missing cloud metadata SSRF deny rule (169.254.169.254 / link-local)",
                                filename, 0, "http_access", "Define 'acl to_linklocal dst 169.254.0.0/16 fe80::/10' and 'http_access deny to_linklocal'."))

    return findings


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Audit Squid squid.conf for SSRF, open-proxy, and ACL risks.")
    parser.add_argument("config", help="Path to squid.conf")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    p = Path(args.config)
    findings = audit_squid_conf(p.read_text(encoding="utf-8"), str(p))
    if args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.file}:{f.line}) {f.title}")
        if not findings:
            print("OK: No security findings detected.")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
