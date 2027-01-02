"""Tinyproxy Forward Proxy ACL & ConnectPort Hardening Auditor."""
from __future__ import annotations
import argparse
import json
import sys


def audit_config(text: str):
    directives = {}
    lines = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) == 2:
            k = parts[0].lower()
            directives.setdefault(k, []).append(parts[1].strip())
            lines.setdefault(k, lineno)

    findings = []
    def add(rule_id, severity, cwe, msg, fix, key=None):
        findings.append({
            "rule_id": rule_id, "severity": severity, "cwe": cwe,
            "line": lines.get(key, 0), "message": msg, "remediation": fix,
        })

    allows = directives.get("allow", [])
    if not allows or any(a in ("0.0.0.0/0", "::/0", "0.0.0.0") for a in allows):
        add("TPROXY-001", "CRITICAL", "CWE-284", "Open proxy ACL detected (missing Allow or 0.0.0.0/0)", "Restrict Allow to loopback or trusted private CIDRs.", "allow")
    listens = directives.get("listen", ["0.0.0.0"])
    if any(l in ("0.0.0.0", "::") for l in listens):
        add("TPROXY-002", "HIGH", "CWE-668", f"Tinyproxy listens on all interfaces ({listens})", "Bind Listen to 127.0.0.1 or a private interface IP.", "listen")
    users = [u.lower() for u in directives.get("user", ["root"])]
    if "root" in users:
        add("TPROXY-003", "CRITICAL", "CWE-250", "Tinyproxy configured to run as root", "Drop privileges using 'User tinyproxy' and 'Group tinyproxy'.", "user")
    cports = directives.get("connectport", [])
    if not cports:
        add("TPROXY-004", "HIGH", "CWE-918", "ConnectPort unset; CONNECT tunneling allowed to arbitrary ports (SSRF/pivoting)", "Restrict to 'ConnectPort 443' only.", "connectport")
    elif any(p not in ("443", "8443") for p in cports):
        add("TPROXY-005", "HIGH", "CWE-918", f"Non-TLS ConnectPort allowed ({cports}), enabling SSH/internal port pivoting", "Remove non-HTTPS ConnectPort entries (e.g., 22, 80).", "connectport")
    if (directives.get("disableviaheader", ["no"])[-1]).lower() != "yes":
        add("TPROXY-006", "LOW", "CWE-200", "DisableViaHeader is off, leaking proxy version and internal hostname", "Set 'DisableViaHeader Yes'.", "disableviaheader")
    try:
        mc = int(directives.get("maxclients", ["100"])[-1])
    except ValueError:
        mc = 999
    if mc > 200:
        add("TPROXY-007", "MEDIUM", "CWE-770", f"MaxClients={mc} risks memory/FD exhaustion under flood", "Cap MaxClients to <= 128 for lightweight deployments.", "maxclients")
    if "timeout" not in directives:
        add("TPROXY-008", "LOW", "CWE-400", "Idle connection Timeout is not explicitly set", "Set 'Timeout 60' to reclaim slowloris/stalled sockets.", "timeout")
    return findings



def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Tinyproxy Forward Proxy ACL & ConnectPort Hardening Auditor")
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
