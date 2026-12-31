#!/usr/bin/env python3
"""
P06: Wallabag Self-Hosted Read-It-Later (.env) Security Auditor
Batch: 20261231-gem-56b8 (gem56b8)
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

WEAK_SECRETS = {"", "ovmpmol6j2b6va4f", "thistokenisnotsosecretchangeit", "changeme", "secret", "wallabag", "password", "123456"}
LOOPBACK = {"localhost", "127.0.0.1", "::1"}


def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        line = re.sub(r"^export\s+", "", line)
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if v and v[0] in ("'", '"'):
            q = v[0]
            end_q = v.find(q, 1)
            v = v[1:end_q] if end_q != -1 else v[1:]
        elif " #" in v:
            v = v.split(" #", 1)[0].strip()
        env[k] = v
    return env


def audit_env(env: dict) -> list:
    findings = []

    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # 1. Default/weak Symfony secret
    sec = env.get("SYMFONY__ENV__SECRET", "")
    if sec.lower() in WEAK_SECRETS or len(sec) < 32:
        add("WLB-WEAK-SECRET", "CRITICAL", f"SYMFONY__ENV__SECRET is default or < 32 chars (len={len(sec)}).",
            "Generate a >= 32-char random hex secret for SYMFONY__ENV__SECRET.")

    # 2. Plaintext HTTP domain_name
    dom = env.get("SYMFONY__ENV__DOMAIN_NAME", "")
    if dom:
        u = urlparse(dom)
        if u.scheme == "http" and (u.hostname or "").lower() not in LOOPBACK:
            add("WLB-HTTP-DOMAIN", "HIGH", f"SYMFONY__ENV__DOMAIN_NAME uses plaintext HTTP ('{dom}').",
                "Serve Wallabag over HTTPS and update SYMFONY__ENV__DOMAIN_NAME=https://...")

    # 3. Public registration enabled
    reg_open = env.get("SYMFONY__ENV__FOSUSER_REGISTRATION", "false").lower() in {"true", "1"}
    if reg_open:
        add("WLB-OPEN-SIGNUP", "HIGH", "SYMFONY__ENV__FOSUSER_REGISTRATION=true allows public user registration.",
            "Set SYMFONY__ENV__FOSUSER_REGISTRATION=false on private instances.")

    # 4. Email confirmation disabled when registration is open
    if reg_open and env.get("SYMFONY__ENV__FOSUSER_CONFIRMATION", "true").lower() in {"false", "0"}:
        add("WLB-NO-EMAIL-CONFIRM", "MEDIUM", "SYMFONY__ENV__FOSUSER_CONFIRMATION=false skips email verification.",
            "Set SYMFONY__ENV__FOSUSER_CONFIRMATION=true.")

    # 5. Weak DB password when using non-sqlite DB
    db_driver = env.get("SYMFONY__ENV__DATABASE_DRIVER", "pdo_sqlite").lower()
    if "sqlite" not in db_driver:
        db_pw = env.get("SYMFONY__ENV__DATABASE_PASSWORD", "")
        if db_pw.lower() in WEAK_SECRETS or len(db_pw) < 12:
            add("WLB-WEAK-DB-PASS", "CRITICAL", "SYMFONY__ENV__DATABASE_PASSWORD is weak or < 12 chars.",
                "Use a >= 16-char random database password.")

    # 6. 2FA disabled
    if env.get("SYMFONY__ENV__TWOFACTOR_AUTH", "true").lower() in {"false", "0"}:
        add("WLB-2FA-DISABLED", "MEDIUM", "SYMFONY__ENV__TWOFACTOR_AUTH=false disables 2FA support.",
            "Keep SYMFONY__ENV__TWOFACTOR_AUTH=true.")

    # 7. Debug mode / dev environment
    if env.get("APP_DEBUG", "0").lower() in {"1", "true"} or env.get("APP_ENV", "prod").lower() not in {"prod", "production"}:
        add("WLB-DEBUG-MODE", "HIGH", "APP_DEBUG=true or non-prod APP_ENV exposes Symfony profiler/stack traces.",
            "Set APP_ENV=prod and APP_DEBUG=0.")

    return findings


def self_test() -> int:
    insecure = '''
SYMFONY__ENV__SECRET=ThisTokenIsNotSoSecretChangeIt
SYMFONY__ENV__DOMAIN_NAME="http://read.example.com" # inline
SYMFONY__ENV__FOSUSER_REGISTRATION=true
SYMFONY__ENV__FOSUSER_CONFIRMATION=false
SYMFONY__ENV__DATABASE_DRIVER=pdo_pgsql
SYMFONY__ENV__DATABASE_PASSWORD=wallabag
SYMFONY__ENV__TWOFACTOR_AUTH=false
APP_ENV=dev
'''
    hardened = '''
SYMFONY__ENV__SECRET=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b
SYMFONY__ENV__DOMAIN_NAME=https://read.example.com
SYMFONY__ENV__FOSUSER_REGISTRATION=false
SYMFONY__ENV__FOSUSER_CONFIRMATION=true
SYMFONY__ENV__DATABASE_DRIVER=pdo_pgsql
SYMFONY__ENV__DATABASE_PASSWORD=K9xR4mQ7vL2pZ8wN5yB3
SYMFONY__ENV__TWOFACTOR_AUTH=true
APP_ENV=prod
APP_DEBUG=0
'''
    f_bad = audit_env(parse_env(insecure))
    f_good = audit_env(parse_env(hardened))
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"WALLABAG SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Wallabag .env Security Auditor")
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if not args.env_file:
        ap.error("Provide .env path or --self-test")
    try:
        text = Path(args.env_file).read_text(encoding="utf-8")
    except Exception as exc:
        print(f"ERROR: failed to read {args.env_file}: {exc}", file=sys.stderr)
        sys.exit(2)
    findings = audit_env(parse_env(text))
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)


if __name__ == "__main__":
    main()
