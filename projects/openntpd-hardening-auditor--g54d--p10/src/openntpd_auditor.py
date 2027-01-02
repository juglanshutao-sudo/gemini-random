"""OpenNTPD ntpd.conf HTTPS Constraints, Listen & Upstream Hardening Auditor."""
from __future__ import annotations
import argparse
import json
import sys


import re

def audit_config(text: str):
    findings = []
    lines_list = text.splitlines()
    servers = []
    listens = []
    constraints = []
    for lineno, raw in enumerate(lines_list, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        low = line.lower()
        if low.startswith("listen on"):
            listens.append((lineno, line))
        elif low.startswith("server ") or low.startswith("servers "):
            servers.append((lineno, line))
        elif low.startswith("constraint from") or low.startswith("constraints from"):
            constraints.append((lineno, line))

    def add(rule_id, severity, cwe, line, msg, fix):
        findings.append({
            "rule_id": rule_id, "severity": severity, "cwe": cwe,
            "line": line, "message": msg, "remediation": fix,
        })

    for ln, l in listens:
        if "*" in l or "0.0.0.0" in l or "::" in l:
            add("ONTP-001", "HIGH", "CWE-406", ln, f"Wildcard NTP listener '{l}' risks NTP amplification/abuse", "Bind 'listen on 127.0.0.1' or omit listen for client-only nodes.")
    if not constraints:
        add("ONTP-002", "CRITICAL", "CWE-345", 0, "No HTTPS 'constraint(s) from' configured; vulnerable to unauthenticated NTP time-spoofing", "Add at least two HTTPS 'constraint from' anchors (e.g., https://www.google.com/ and https://9.9.9.9/).")
    elif len(constraints) < 2:
        add("ONTP-003", "MEDIUM", "CWE-345", constraints[0][0], "Only 1 HTTPS constraint source configured (single point of failure)", "Configure >= 2 independent HTTPS constraint endpoints.")
    for ln, c in constraints:
        if "http://" in c.lower():
            add("ONTP-004", "CRITICAL", "CWE-319", ln, f"Insecure plaintext http:// constraint: {c}", "Use https:// URLs only for OpenNTPD constraints.")
    if len(servers) < 2:
        add("ONTP-005", "HIGH", "CWE-754", servers[0][0] if servers else 0, f"Only {len(servers)} upstream NTP server(s); cannot detect falseticker/byzantine clock", "Configure >= 3 independent upstream servers or a pool ('servers pool.ntp.org').")
    if any(re.search(r"\b(192\.0\.2\.|198\.51\.100\.|203\.0\.113\.)", s[1]) for s in servers):
        add("ONTP-006", "MEDIUM", "CWE-1188", servers[0][0], "TEST-NET documentation IP used as NTP server", "Replace with production stratum-1/2 NTP servers or pool.ntp.org.")
    return findings



def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="OpenNTPD ntpd.conf HTTPS Constraints, Listen & Upstream Hardening Auditor")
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
