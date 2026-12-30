#!/usr/bin/env python3
"""Zero-dependency MongoDB mongod.conf Security Policy Auditor (P06).

Audits MongoDB YAML configuration files against CIS MongoDB Benchmark:
MGO-001: security.authorization not set to 'enabled'
MGO-002: Wildcard network exposure (bindIp: 0.0.0.0 / 0.0.0.0/0 / :: / [::] / ::0 or bindIpAll: true)
MGO-003: Missing or disabled TLS/SSL transport (net.tls.mode != requireTLS)
MGO-004: Server-side JavaScript enabled (security.javascriptEnabled != false)
MGO-005: Missing auditLog configuration (auditLog.destination)
MGO-006: setParameter.enableLocalhostAuthBypass not explicitly false
MGO-007: Default port 27017 exposed without requireTLS
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

WILDCARD_BIND_IPS = {"0.0.0.0", "0.0.0.0/0", "::", "[::]", "::0", "::/0", "*"}


def audit_mongod_conf(text: str) -> list[dict]:
    findings: list[dict] = []

    def add(rule: str, sev: str, line: int, msg: str) -> None:
        findings.append({"rule": rule, "severity": sev, "line": line, "message": msg})

    auth_enabled = False
    auth_seen = False
    tls_required = False
    tls_mode_seen = False
    js_disabled = False
    js_seen = False
    has_audit_log = False
    localhost_bypass_disabled = False
    localhost_bypass_seen = False
    port_val = "27017"

    section = ""
    subsection = ""

    for lineno, raw in enumerate(text.splitlines(), start=1):
        # Strip inline comments BEFORE checking YAML section headers
        code = raw.split("#", 1)[0].rstrip()
        s = code.strip()
        if not s:
            continue
        indent = len(code) - len(code.lstrip(" "))

        if indent == 0 and s.endswith(":"):
            section = s[:-1].strip().lower()
            subsection = ""
            continue
        if indent > 0 and s.endswith(":"):
            subsection = s[:-1].strip().lower()
            continue

        if ":" not in s:
            continue
        k, v = [x.strip() for x in s.split(":", 1)]
        kl = k.lower()
        vl = v.strip("'\"").lower()

        if section == "security" and kl == "authorization":
            auth_seen = True
            if vl == "enabled":
                auth_enabled = True
            else:
                add("MGO-001", "CRITICAL", lineno, f"security.authorization is '{vl}'; must be 'enabled'.")
        elif section == "net" and kl == "bindip":
            ips = [x.strip(" '\"[]") for x in vl.split(",")]
            raw_ips = [x.strip(" '\"") for x in vl.split(",")]
            if any(ip in WILDCARD_BIND_IPS for ip in raw_ips) or any(ip in WILDCARD_BIND_IPS for ip in ips):
                add("MGO-002", "CRITICAL", lineno, f"MongoDB binds to wildcard interface ('{v}'); bind to loopback or private IP.")
        elif section == "net" and kl == "bindipall" and vl == "true":
            add("MGO-002", "CRITICAL", lineno, "net.bindIpAll is true; restricts network isolation.")
        elif section == "net" and subsection in ("tls", "ssl", "") and kl == "mode":
            tls_mode_seen = True
            if vl == "requiretls":
                tls_required = True
            elif vl in ("disabled", "allowtls", "prefertls", "requiressl"):
                if vl == "requiressl":
                    tls_required = True
                else:
                    add("MGO-003", "HIGH", lineno, f"net.tls.mode is '{vl}'; enforce 'requireTLS' for encrypted transport.")
        elif section == "security" and kl == "javascriptenabled":
            js_seen = True
            if vl == "false":
                js_disabled = True
            else:
                add("MGO-004", "MEDIUM", lineno, "Server-side JavaScript is enabled; set security.javascriptEnabled: false unless required.")
        elif section == "auditlog" and kl == "destination" and vl:
            has_audit_log = True
        elif section == "setparameter" and kl == "enablelocalhostauthbypass":
            localhost_bypass_seen = True
            if vl == "false":
                localhost_bypass_disabled = True
            elif vl == "true":
                add("MGO-006", "HIGH", lineno, "enableLocalhostAuthBypass is true; disable after initial admin bootstrap.")
        elif section == "net" and kl == "port":
            port_val = vl

    # Only emit missing-directive findings when the key was never seen (eliminates duplicate emissions)
    if not auth_enabled and not auth_seen:
        add("MGO-001", "CRITICAL", 0, "security.authorization: enabled is missing; database accepts unauthenticated access.")
    if not tls_required and not tls_mode_seen:
        add("MGO-003", "HIGH", 0, "net.tls.mode: requireTLS is not configured.")
    if not js_disabled and not js_seen:
        add("MGO-004", "MEDIUM", 0, "security.javascriptEnabled: false is not explicitly set.")
    if not has_audit_log:
        add("MGO-005", "LOW", 0, "auditLog.destination is not configured for compliance auditing.")
    if not localhost_bypass_disabled and not localhost_bypass_seen:
        add("MGO-006", "LOW", 0, "setParameter.enableLocalhostAuthBypass: false is not explicitly configured.")
    if port_val == "27017" and not tls_required:
        add("MGO-007", "LOW", 0, "Default MongoDB port 27017 active without requireTLS.")

    return findings


def self_test() -> int:
    bad = """
net: # network config
  port: 27017
  bindIp: [::], 0.0.0.0/0
  tls: # transport encryption
    mode: disabled
security: # auth section
  authorization: disabled
  javascriptEnabled: true
setParameter:
  enableLocalhostAuthBypass: true
"""
    f_bad = audit_mongod_conf(bad)
    rules = [x["rule"] for x in f_bad]
    assert set(rules) == {"MGO-001", "MGO-002", "MGO-003", "MGO-004", "MGO-005", "MGO-006", "MGO-007"}, f"Unexpected: {rules}"
    assert len(rules) == 7, f"Expected zero duplicate rules (7 findings), got {len(rules)}: {f_bad}"

    good = """
net: # hardened network
  port: 27018
  bindIp: 127.0.0.1
  tls: # tls required
    mode: requireTLS
    certificateKeyFile: /etc/ssl/mongodb.pem
security: # auth enabled
  authorization: enabled
  javascriptEnabled: false
auditLog: # json audit
  destination: file
  path: /var/log/mongodb/audit.json
setParameter:
  enableLocalhostAuthBypass: false
"""
    f_good = audit_mongod_conf(good)
    assert len(f_good) == 0, f"Expected 0 findings, got {f_good}"
    print("mongo_sec_audit self-test: 2/2 PASS (no duplicate rules, inline comments & section scoping verified; hardened = 0)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="MongoDB mongod.conf Security Policy Auditor")
    ap.add_argument("file", nargs="?", help="Path to mongod.conf")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.error("Provide a mongod.conf path or --self-test")
    res = audit_mongod_conf(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    return 1 if any(x["severity"] in ("HIGH", "CRITICAL") for x in res) else 0


if __name__ == "__main__":
    raise SystemExit(main())
