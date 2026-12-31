#!/usr/bin/env python3
"""Casdoor conf/app.conf IAM Security Auditor (Batch 70 P10)."""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
WEAK_PWS = {"", "123", "123456", "12345678", "admin", "password", "casdoor", "root", "secret", "changeme"}


def parse_beego_conf(text: str) -> Dict[str, Tuple[str, int]]:
    """Quote-aware Beego INI parser supporting '#' and ';' comments."""
    cfg: Dict[str, Tuple[str, int]] = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";") or (line.startswith("[") and line.endswith("]")):
            continue
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if val and val[0] in ("'", '"'):
            quote = val[0]
            out, esc = [], False
            for ch in val[1:]:
                if esc:
                    out.append(ch)
                    esc = False
                elif ch == "\\" and quote == '"':
                    esc = True
                elif ch == quote:
                    break
                else:
                    out.append(ch)
            val = "".join(out)
        else:
            for mark in (" #", " ;", "\t#", "\t;"):
                idx = val.find(mark)
                if idx != -1:
                    val = val[:idx].strip()
        cfg[key] = (val, lineno)
    return cfg


def _is_truthy(v: str) -> bool:
    return v.strip().lower() in {"1", "true", "yes", "on"}


def audit_casdoor_conf(text: str) -> List[Dict[str, object]]:
    cfg = parse_beego_conf(text)
    findings: List[Dict[str, object]] = []

    def add(rule: str, sev: str, key: str, line: int, msg: str, rem: str) -> None:
        findings.append({"rule": rule, "severity": sev, "key": key, "line": line, "message": msg, "remediation": rem})

    # 1. runmode
    if "runmode" in cfg and cfg["runmode"][0].strip().lower() != "prod":
        add("CAS-001", "HIGH", "runmode", cfg["runmode"][1],
            f"runmode={cfg['runmode'][0]} enables Beego development/debug behavior.",
            "Set runmode = prod in production deployments.")

    # 2. isDemoMode
    if "isDemoMode" in cfg and _is_truthy(cfg["isDemoMode"][0]):
        add("CAS-002", "CRITICAL", "isDemoMode", cfg["isDemoMode"][1],
            "isDemoMode=true exposes demo-mode relaxations unsuitable for production IAM.",
            "Set isDemoMode = false.")

    # 3. dataSourceName credentials & remote TLS
    if "dataSourceName" in cfg:
        dsn, ln = cfg["dataSourceName"]
        # MySQL style: user:pass@tcp(host:port)/db?params  or Postgres style: user=.. password=.. host=.. sslmode=..
        m_mysql = re.match(r"^([^:]+):(.+)@tcp\(((?:\[[^\]]+\]|[^):]+))(?::\d+)?\)", dsn)
        if m_mysql:
            _, pw, host = m_mysql.groups()
            if pw.strip().lower() in WEAK_PWS or len(pw.strip()) < 8:
                add("CAS-003", "CRITICAL", "dataSourceName", ln,
                    "MySQL dataSourceName uses an empty, short, or default password.",
                    "Rotate DB password to a >= 16-character random secret.")
            if host.strip("[]").lower() not in LOCAL_HOSTS and "tls=true" not in dsn.lower() and "tls=preferred" not in dsn.lower():
                add("CAS-004", "MEDIUM", "dataSourceName", ln,
                    f"Remote MySQL host '{host}' lacks tls=true in dataSourceName.",
                    "Append ?tls=true (or custom CA profile) to dataSourceName.")
        else:
            pw_m = re.search(r"password=([^\s]+)", dsn)
            host_m = re.search(r"host=([^\s]+)", dsn)
            if pw_m and (pw_m.group(1).strip().lower() in WEAK_PWS or len(pw_m.group(1).strip()) < 8):
                add("CAS-003", "CRITICAL", "dataSourceName", ln,
                    "Database DSN uses a weak or default password.",
                    "Use a strong unique database password.")
            if host_m and host_m.group(1).lower() not in LOCAL_HOSTS and "sslmode=require" not in dsn.lower() and "sslmode=verify-full" not in dsn.lower():
                add("CAS-004", "MEDIUM", "dataSourceName", ln,
                    f"Remote DB host '{host_m.group(1)}' lacks sslmode=require/verify-full.",
                    "Set sslmode=require or sslmode=verify-full in dataSourceName.")

    # 4. origin HTTPS
    if "origin" not in cfg or not cfg["origin"][0].strip():
        add("CAS-005", "MEDIUM", "origin", 0,
            "origin is unset; OIDC/OAuth2 redirect URI validation relies on Host headers.",
            "Explicitly set origin = https://iam.example.com.")
    else:
        orig, ln = cfg["origin"]
        try:
            u = urlparse(orig)
            host = (u.hostname or "").lower()
            if u.scheme.lower() == "http" and host not in LOCAL_HOSTS:
                add("CAS-005", "HIGH", "origin", ln,
                    f"origin uses plaintext HTTP on non-local host '{host}'.",
                    "Serve Casdoor behind HTTPS and set origin = https://...")
        except ValueError:
            add("CAS-005", "MEDIUM", "origin", ln,
                f"origin '{orig}' could not be parsed as a valid URL.", "Set a valid https:// origin.")

    # 5. verificationCodeTimeout
    if "verificationCodeTimeout" in cfg:
        v, ln = cfg["verificationCodeTimeout"]
        try:
            if int(v) > 15 or int(v) <= 0:
                add("CAS-006", "MEDIUM", "verificationCodeTimeout", ln,
                    f"verificationCodeTimeout={v} min exceeds recommended 5-15 min OTP window.",
                    "Set verificationCodeTimeout = 10.")
        except ValueError:
            add("CAS-006", "LOW", "verificationCodeTimeout", ln,
                f"verificationCodeTimeout='{v}' is not an integer.", "Set verificationCodeTimeout = 10.")

    # 6. redisEndpoint without auth on remote host
    if "redisEndpoint" in cfg and cfg["redisEndpoint"][0].strip():
        ep, ln = cfg["redisEndpoint"]
        parts = ep.split(",")
        ep0 = parts[0].strip()
        if ep0.startswith("[") and "]" in ep0:
            host = ep0[1:ep0.index("]")].strip().lower()
        else:
            host = ep0.rsplit(":", 1)[0].strip().lower() if ":" in ep0 else ep0.lower()
        pw = parts[2].strip() if len(parts) >= 3 else ""
        if host not in LOCAL_HOSTS and (not pw or pw.lower() in WEAK_PWS):
            add("CAS-007", "HIGH", "redisEndpoint", ln,
                f"Remote Redis endpoint '{host}' has no password or a weak password.",
                "Configure Redis AUTH password and TLS for remote session storage.")

    # 7. ldapServerPort plaintext 389
    if "ldapServerPort" in cfg and cfg["ldapServerPort"][0].strip() == "389":
        add("CAS-008", "MEDIUM", "ldapServerPort", cfg["ldapServerPort"][1],
            "ldapServerPort=389 exposes plaintext LDAP; prefer LDAPS (636).",
            "Use LDAPS on port 636 with TLS certificates.")

    return findings


def run_self_test() -> None:
    vuln = """
appname = casdoor
httpport = 8000
runmode = dev
isDemoMode = true
dataSourceName = root:123456@tcp(10.0.1.50:3306)/
origin = http://iam.corp.example.com
verificationCodeTimeout = 60
redisEndpoint = 10.0.1.60:6379,0,
ldapServerPort = 389
"""
    f1 = audit_casdoor_conf(vuln)
    r1 = {f["rule"] for f in f1}
    assert {"CAS-001", "CAS-002", "CAS-003", "CAS-004", "CAS-005", "CAS-006", "CAS-007", "CAS-008"}.issubset(r1), r1

    hard = """
appname = casdoor
httpport = 8000
runmode = prod
isDemoMode = false
dataSourceName = casdoor:Sup3rStr0ngDbPass!@tcp(10.0.1.50:3306)/casdoor?tls=true
origin = https://iam.corp.example.com
verificationCodeTimeout = 10
redisEndpoint = 10.0.1.60:6379,0,Str0ngRedisAuth2026!
ldapServerPort = 636
"""
    f2 = audit_casdoor_conf(hard)
    assert len(f2) == 0, f"Expected 0 findings, got {f2}"
    print(f"SELF-TEST PASS: vulnerable={len(f1)}, hardened=0")


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit Casdoor conf/app.conf for IAM security risks.")
    ap.add_argument("conf_file", nargs="?", help="Path to Casdoor app.conf")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    ap.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.conf_file:
        ap.print_help()
        return 1
    try:
        findings = audit_casdoor_conf(Path(args.conf_file).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading {args.conf_file}: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} ({f['key']} L{f['line']}): {f['message']}")
        if not findings:
            print("OK: No Casdoor app.conf security issues detected.")
    return 2 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
