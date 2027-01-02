"""Socat TLS/TCP/Unix Relay Command & Systemd Service Hardening Auditor."""
from __future__ import annotations
import argparse
import json
import sys


import re

def audit_config(text: str):
    findings = []
    lines_list = text.splitlines()
    def find_line(pat):
        for i, l in enumerate(lines_list, 1):
            if re.search(pat, l, re.I):
                return i
        return 0
    def add(rule_id, severity, cwe, msg, fix, pat=""):
        findings.append({
            "rule_id": rule_id, "severity": severity, "cwe": cwe,
            "line": find_line(pat) if pat else 0, "message": msg, "remediation": fix,
        })

    if re.search(r"verify\s*=\s*0", text, re.I):
        add("SOCAT-001", "CRITICAL", "CWE-295", "OPENSSL endpoint uses verify=0, disabling TLS certificate validation", "Set verify=1 with explicit cafile= and commonname=.", r"verify\s*=\s*0")
    if re.search(r"TCP-LISTEN:\d+", text, re.I) and not re.search(r"bind\s*=\s*(127\.0\.0\.1|::1)", text, re.I):
        add("SOCAT-002", "HIGH", "CWE-668", "TCP-LISTEN lacks loopback bind= restriction and exposes relay on all interfaces", "Add bind=127.0.0.1 (or private interface IP).", r"TCP-LISTEN")
    if re.search(r"TCP-LISTEN:\d+", text, re.I) and not re.search(r"range\s*=", text, re.I):
        add("SOCAT-003", "HIGH", "CWE-284", "TCP-LISTEN missing source IP range= allowlist", "Add range=127.0.0.1/32 or trusted CIDR.", r"TCP-LISTEN")
    if re.search(r"\bfork\b", text, re.I) and not re.search(r"max-children\s*=", text, re.I):
        add("SOCAT-004", "HIGH", "CWE-770", "Unbounded fork without max-children= allows process-table DoS", "Add max-children=32 to cap concurrent worker forks.", r"\bfork\b")
    if re.search(r"(SYSTEM:|EXEC:)", text, re.I):
        add("SOCAT-005", "CRITICAL", "CWE-78", "Socat EXEC/SYSTEM address exposes shell/command execution over relay", "Remove SYSTEM:/EXEC: or isolate behind authenticated local Unix sockets.", r"SYSTEM:|EXEC:")
    if re.search(r"^\s*User\s*=\s*root\s*$", text, re.I | re.M):
        add("SOCAT-006", "CRITICAL", "CWE-250", "Systemd service runs socat as root", "Run as dedicated unprivileged user (e.g., User=socat).", r"User\s*=\s*root")
    if "NoNewPrivileges=yes" not in text:
        add("SOCAT-007", "MEDIUM", "CWE-250", "Systemd unit missing NoNewPrivileges=yes sandbox directive", "Add NoNewPrivileges=yes, PrivateTmp=yes, ProtectSystem=strict.", r"\[Service\]")
    if re.search(r"OPENSSL:", text, re.I) and not re.search(r"commonname\s*=", text, re.I):
        add("SOCAT-008", "HIGH", "CWE-297", "OPENSSL client missing commonname= peer identity pinning", "Add commonname=<expected-fqdn> to prevent cross-cert MITM.", r"OPENSSL:")
    return findings



def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Socat TLS/TCP/Unix Relay Command & Systemd Service Hardening Auditor")
    ap.add_argument("config_path", help="Path to config file to audit")
    ap.add_argument("--json", action="store_true", dest="as_json", help="Output findings as JSON")
    ap.add_argument("--strict", action="store_true", help="Return exit code 2 if any finding is detected")
    args = ap.parse_args(argv)

    with open(args.config_path, "r", encoding="utf-8") as f:
        findings = audit_config(f.read())

    if args.as_json:
        print(json.dumps({"file": args.config_path, "count": len(findings), "findings": findings}, indent=2))
    else:
        print(f"Audited {args.config_path}: {len(findings)} finding(s)")
        for item in findings:
            print(f"  [{item['severity']}] {item['rule_id']} ({item['cwe']}) L{item['line']}: {item['message']}")
            print(f"     Fix: {item['remediation']}")
    return 2 if (args.strict and findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
