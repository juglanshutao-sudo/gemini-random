#!/usr/bin/env python3
"""Squid Proxy (squid.conf) ACL & Hardening Security Auditor (V3).
Rules:
  SQD-001: Open proxy via 'http_access allow all' (including 'allow all !bad')
  SQD-002: Missing terminal default-deny 'http_access deny all'
  SQD-003: Missing 'deny !Safe_ports' / 'deny CONNECT !SSL_ports' BEFORE first allow rule
  SQD-004: Information leakage via 'via' != off or 'httpd_suppress_version_string' != on (last-wins)
  SQD-005: Client IP exposure via 'forwarded_for' not in (off, delete, truncate) (last-wins)
  SQD-006: Permissive cache manager access ('http_access allow manager' without restricted ACL)
"""
import argparse, json, re, sys
from pathlib import Path

def strip_comment(line: str) -> str:
    return re.sub(r"(?:^|\s)#.*$", "", line).strip()

def audit_squid(text: str) -> list[dict]:
    findings = []
    http_access_rules = []
    scalars = {}  # last-definition-wins: key -> (lineno, val)
    first_allow_idx = None
    deny_unsafe_idx = None
    deny_connect_idx = None

    for lineno, raw in enumerate(text.splitlines(), 1):
        clean = strip_comment(raw)
        if not clean:
            continue
        toks = clean.split()
        key = toks[0].lower()
        rest = [t.lower() for t in toks[1:]]

        if key == "http_access" and len(rest) >= 2:
            action, acls = rest[0], rest[1:]
            idx = len(http_access_rules)
            http_access_rules.append((lineno, action, acls))
            if action == "allow":
                if first_allow_idx is None:
                    first_allow_idx = idx
                if "all" in acls:
                    findings.append({"rule": "SQD-001", "severity": "CRITICAL", "line": lineno, "message": f"Open proxy: 'http_access allow {' '.join(acls)}' permits broad proxying."})
                if "manager" in acls and len(acls) == 1:
                    findings.append({"rule": "SQD-006", "severity": "HIGH", "line": lineno, "message": "Cache manager allowed without source ACL restriction."})
            elif action == "deny":
                if "!safe_ports" in acls and deny_unsafe_idx is None:
                    deny_unsafe_idx = idx
                if "connect" in acls and "!ssl_ports" in acls and deny_connect_idx is None:
                    deny_connect_idx = idx
        elif key in ("httpd_suppress_version_string", "via", "forwarded_for") and rest:
            scalars[key] = (lineno, rest[0])

    if not http_access_rules or http_access_rules[-1][1:] != ("deny", ["all"]):
        findings.append({"rule": "SQD-002", "severity": "HIGH", "line": 0, "message": "Missing terminal 'http_access deny all' default-deny policy."})

    # SQD-003: both port denies must exist AND precede first allow
    safe_ok = deny_unsafe_idx is not None and (first_allow_idx is None or deny_unsafe_idx < first_allow_idx)
    ssl_ok = deny_connect_idx is not None and (first_allow_idx is None or deny_connect_idx < first_allow_idx)
    if not (safe_ok and ssl_ok):
        findings.append({"rule": "SQD-003", "severity": "HIGH", "line": 0, "message": "Missing 'deny !Safe_ports' and/or 'deny CONNECT !SSL_ports' before the first allow rule."})

    ln_v, val_v = scalars.get("httpd_suppress_version_string", (0, "off"))
    if val_v != "on":
        findings.append({"rule": "SQD-004", "severity": "LOW", "line": ln_v, "message": "httpd_suppress_version_string is not 'on'; Squid version may leak."})
    ln_via, val_via = scalars.get("via", (0, "on"))
    if val_via != "off":
        findings.append({"rule": "SQD-004", "severity": "LOW", "line": ln_via, "message": "'via' is not 'off'; internal proxy topology exposed."})
    ln_ff, val_ff = scalars.get("forwarded_for", (0, "on"))
    if val_ff not in ("off", "delete", "truncate"):
        findings.append({"rule": "SQD-005", "severity": "MEDIUM", "line": ln_ff, "message": f"'forwarded_for {val_ff}' leaks internal client IPs."})
    return findings

def self_test():
    bad = """
http_access allow manager
http_access allow all !bad_sites
http_access deny !Safe_ports
forwarded_for on
via on
httpd_suppress_version_string off
"""
    f_bad = audit_squid(bad)
    rules = {f["rule"] for f in f_bad}
    assert rules == {"SQD-001", "SQD-002", "SQD-003", "SQD-004", "SQD-005", "SQD-006"}, f"Missing rules: {rules}"

    good = """
acl localnet src 10.0.0.0/8
acl pat url_regex foo#bar
http_access deny !Safe_ports
http_access deny CONNECT !SSL_ports
http_access allow localhost manager
http_access deny manager
http_access allow localnet
http_access deny all
forwarded_for on
forwarded_for delete
httpd_suppress_version_string on
via off
"""
    f_good = audit_squid(good)
    assert f_good == [], f"Expected 0 findings on hardened squid.conf (last-wins), got {f_good}"
    print(json.dumps({"status": "PASS", "bad_findings": len(f_bad), "good_findings": 0}, indent=2))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.config:
        ap.error("Provide squid.conf path or --self-test")
    findings = audit_squid(Path(args.config).read_text(encoding="utf-8"))
    print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)

if __name__ == "__main__":
    main()
