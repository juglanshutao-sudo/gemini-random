#!/usr/bin/env python3
"""Valkey (valkey.conf) In-Memory Data Store Security Configuration Auditor."""
import argparse
import json
import shlex
from pathlib import Path

SEVERITY_WEIGHT = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
DANGEROUS_CMDS = {"FLUSHALL", "FLUSHDB", "CONFIG", "DEBUG", "SHUTDOWN", "MODULE"}

def parse_valkey_conf(text: str) -> dict:
    directives = {}
    multi = {"rename-command": [], "user": []}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        try:
            parts = shlex.split(line)
        except ValueError:
            parts = line.split()
        if not parts:
            continue
        key = parts[0].lower()
        vals = parts[1:]
        if key in multi:
            multi[key].append(vals)
        else:
            directives[key] = vals
    directives["_multi"] = multi
    return directives

def audit_valkey_conf(text: str) -> dict:
    d = parse_valkey_conf(text)
    findings = []

    def add(rule_id, severity, cwe, title, detail, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "cwe": cwe,
            "title": title, "detail": detail, "remediation": remediation
        })

    # VK-001: Wildcard bind
    bind = d.get("bind", [])
    if not bind or any(b in ("0.0.0.0", "::", "*") for b in bind):
        add("VK-001", "CRITICAL", "CWE-668", "Valkey bound to wildcard/all interfaces",
            f"bind={' '.join(bind) if bind else '(unset)'}.",
            "Restrict bind to 127.0.0.1 -::1 or a private VPC interface.")

    # VK-002: Protected mode disabled
    pm = (d.get("protected-mode") or ["yes"])[0].lower()
    if pm == "no":
        add("VK-002", "CRITICAL", "CWE-284", "protected-mode disabled",
            "protected-mode no removes loopback safeguard against unauthenticated access.",
            "Set protected-mode yes.")

    # VK-003: Missing authentication or enabled nopass ACL user
    req_pass = (d.get("requirepass") or [""])[0]
    aclfile = (d.get("aclfile") or [""])[0]
    users = d["_multi"]["user"]
    enabled_nopass_users = [
        u[0] for u in users
        if u and "nopass" in [t.lower() for t in u[1:]] and "off" not in [t.lower() for t in u[1:]]
    ]
    has_auth = bool(req_pass) or bool(aclfile) or any("nopass" not in [t.lower() for t in u[1:]] and "on" in [t.lower() for t in u[1:]] for u in users if u)
    if not has_auth or enabled_nopass_users:
        detail = (
            f"Enabled ACL user(s) allow unauthenticated access via nopass: {', '.join(enabled_nopass_users)}."
            if enabled_nopass_users
            else "Neither requirepass, aclfile, nor passworded ACL users are configured."
        )
        add("VK-003", "CRITICAL", "CWE-306", "Missing authentication or enabled nopass ACL user",
            detail,
            "Configure ACL users via aclfile (disable default nopass) or set a strong requirepass (>=20 chars).")
    if req_pass and len(req_pass) < 20:
        add("VK-004", "HIGH", "CWE-521", "Weak requirepass length",
            f"requirepass is only {len(req_pass)} characters (<20; fast brute-forceable in Valkey).",
            "Use a random 32+ character password or SHA-256 hashed ACL credentials.")

    # VK-005: Plaintext port still enabled or TLS not configured
    port = (d.get("port") or ["6379"])[0]
    tls_port = (d.get("tls-port") or ["0"])[0]
    tls_cert = (d.get("tls-cert-file") or [""])[0]
    tls_key = (d.get("tls-key-file") or [""])[0]
    if tls_port == "0" or not tls_cert or not tls_key:
        add("VK-005", "HIGH", "CWE-319", "TLS port or certificate/key not configured",
            f"tls-port={tls_port}, tls-cert-file={'set' if tls_cert else 'unset'}, tls-key-file={'set' if tls_key else 'unset'}.",
            "Enable tls-port 6379 with tls-cert-file, tls-key-file, and tls-ca-cert-file, and set port 0.")
    if tls_port != "0" and port != "0":
        add("VK-006", "HIGH", "CWE-319", "Plaintext port left open alongside TLS",
            f"port {port} remains open while tls-port {tls_port} is active.",
            "Set port 0 to enforce TLS-only connections.")

    # VK-007: TLS client auth disabled
    if tls_port != "0" and (d.get("tls-auth-clients") or ["yes"])[0].lower() == "no":
        add("VK-007", "MEDIUM", "CWE-295", "TLS mutual authentication disabled",
            "tls-auth-clients no skips client certificate verification.",
            "Set tls-auth-clients yes for mTLS.")

    # VK-008: Weak TLS protocols
    tls_protos = " ".join(d.get("tls-protocols", []))
    if set(tls_protos.split()) & {"TLSv1", "TLSv1.0", "TLSv1.1", "SSLv2", "SSLv3"}:
        add("VK-008", "HIGH", "CWE-327", "Deprecated TLS protocols allowed",
            f"tls-protocols='{tls_protos}'.",
            'Set tls-protocols "TLSv1.2 TLSv1.3".')

    # VK-009: Dangerous runtime commands enabled
    if (d.get("enable-debug-command") or ["no"])[0].lower() == "yes":
        add("VK-009", "HIGH", "CWE-489", "enable-debug-command enabled for remote clients",
            "enable-debug-command yes permits remote DEBUG SEGFAULT/SLEEP/CRASH.",
            "Set enable-debug-command no.")
    if (d.get("enable-module-command") or ["no"])[0].lower() == "yes":
        add("VK-010", "CRITICAL", "CWE-94", "enable-module-command enabled remotely",
            "enable-module-command yes allows loading arbitrary shared libraries (.so).",
            "Set enable-module-command no.")
    if (d.get("enable-protected-configs") or ["no"])[0].lower() == "yes":
        add("VK-011", "HIGH", "CWE-284", "enable-protected-configs allows remote CONFIG SET",
            "Remote clients can alter dir/dbfilename/logfile paths (classic RCE vector).",
            "Set enable-protected-configs no.")

    # VK-012: Dangerous commands not restricted via rename-command or ACL
    renamed = {rc[0].upper() for rc in d["_multi"]["rename-command"] if len(rc) >= 2 and rc[1] == ""}
    if not aclfile and not users and not DANGEROUS_CMDS.issubset(renamed):
        missing = sorted(DANGEROUS_CMDS - renamed)
        add("VK-012", "MEDIUM", "CWE-250", "Dangerous administrative commands not restricted",
            f"Commands not disabled/renamed and no ACL file present: {', '.join(missing)}.",
            "Restrict -@dangerous via ACL rules or disable with rename-command <CMD> \"\".")

    deduction = sum(SEVERITY_WEIGHT.get(f["severity"], 0) for f in findings)
    score = max(0, 100 - deduction)
    return {
        "tool": "valkey-conf-cache-sec-auditor",
        "score": score,
        "risk_level": "CRITICAL" if score < 40 else ("HIGH" if score < 70 else ("MEDIUM" if score < 90 else "LOW")),
        "finding_count": len(findings),
        "findings": findings,
    }

VULN_CONF = """
bind 0.0.0.0
protected-mode no
port 6379
enable-debug-command yes
enable-module-command yes
enable-protected-configs yes
"""

HARD_CONF = """
bind 127.0.0.1 -::1
protected-mode yes
port 0
tls-port 6379
tls-cert-file /etc/valkey/tls/valkey.crt
tls-key-file /etc/valkey/tls/valkey.key
tls-ca-cert-file /etc/valkey/tls/ca.crt
tls-auth-clients yes
tls-protocols "TLSv1.2 TLSv1.3"
aclfile /etc/valkey/users.acl
enable-debug-command no
enable-module-command no
enable-protected-configs no
"""

def self_test():
    v = audit_valkey_conf(VULN_CONF)
    h = audit_valkey_conf(HARD_CONF)
    assert v["finding_count"] >= 8 and v["score"] == 0, f"Unexpected vuln: {v}"
    assert h["finding_count"] == 0 and h["score"] == 100, f"Unexpected hard: {h}"
    print(f"VALKEY AUDITOR SELF-TEST PASS (vuln={v['finding_count']} findings/score={v['score']}, hardened={h['finding_count']} findings/score={h['score']})")

def main():
    ap = argparse.ArgumentParser(description="Audit Valkey valkey.conf for security misconfigurations")
    ap.add_argument("config", nargs="?", help="Path to valkey.conf")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        ap.error("Provide a valkey.conf path or --self-test")
    res = audit_valkey_conf(Path(args.config).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Score: {res['score']}/100 ({res['risk_level']}) — {res['finding_count']} findings")
        for f in res["findings"]:
            print(f"  [{f['severity']}] {f['rule_id']} ({f['cwe']}): {f['title']} -> {f['remediation']}")

if __name__ == "__main__":
    main()
