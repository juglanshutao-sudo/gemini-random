"""Privoxy HTTP Privacy Proxy Access, Forwarding & Remote-Toggle Hardening Auditor."""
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

    listens = directives.get("listen-address", ["0.0.0.0:8118"])
    if any(l.startswith("0.0.0.0:") or l.startswith("[::]:") or l.startswith(":") for l in listens):
        add("PRIV-001", "CRITICAL", "CWE-668", f"Privoxy exposed on wildcard interface ({listens})", "Bind listen-address to 127.0.0.1:8118.", "listen-address")
    if directives.get("enable-edit-actions", ["0"])[-1] == "1":
        add("PRIV-002", "CRITICAL", "CWE-284", "enable-edit-actions=1 allows remote modification of filter/action rules via web UI", "Set 'enable-edit-actions 0'.", "enable-edit-actions")
    if directives.get("enable-remote-toggle", ["0"])[-1] == "1":
        add("PRIV-003", "HIGH", "CWE-284", "enable-remote-toggle=1 lets any client disable filtering globally", "Set 'enable-remote-toggle 0'.", "enable-remote-toggle")
    if directives.get("enable-remote-http-toggle", ["0"])[-1] == "1":
        add("PRIV-004", "HIGH", "CWE-284", "enable-remote-http-toggle=1 lets malicious headers bypass Privoxy filtering", "Set 'enable-remote-http-toggle 0'.", "enable-remote-http-toggle")
    if directives.get("enforce-blocks", ["0"])[-1] != "1":
        add("PRIV-005", "MEDIUM", "CWE-863", "enforce-blocks=0 lets users click through blocked malicious domains", "Set 'enforce-blocks 1'.", "enforce-blocks")
    if directives.get("accept-intercepted-requests", ["0"])[-1] == "1":
        add("PRIV-006", "HIGH", "CWE-441", "accept-intercepted-requests=1 enables transparent proxy loop/SSRF abuse", "Set 'accept-intercepted-requests 0' unless strictly behind firewall NAT.", "accept-intercepted-requests")
    permits = directives.get("permit-access", [])
    if any(p.startswith("0.0.0.0/0") or p.startswith("::/0") for p in permits):
        add("PRIV-007", "CRITICAL", "CWE-284", "permit-access 0.0.0.0/0 opens proxy to all hosts", "Restrict permit-access to 127.0.0.1/32 or trusted subnet.", "permit-access")
    if "max-client-connections" not in directives:
        add("PRIV-008", "LOW", "CWE-770", "max-client-connections is unset", "Set 'max-client-connections 64' to prevent FD exhaustion.", "max-client-connections")
    return findings



def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Privoxy HTTP Privacy Proxy Access, Forwarding & Remote-Toggle Hardening Auditor")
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
