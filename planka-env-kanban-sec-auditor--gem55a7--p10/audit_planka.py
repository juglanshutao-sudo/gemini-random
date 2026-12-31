#!/usr/bin/env python3
"""
P10: Planka Self-Hosted Kanban Board (.env) Security Auditor
Batch: 20261231-gem-55a7 (gem55a7)
"""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

WEAK_SECRETS = {"", "notsecretkey", "changeme", "secret", "planka", "password", "123456"}


def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].strip()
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

    # 1. Weak or default SECRET_KEY
    sk = env.get("SECRET_KEY", "")
    if sk.lower() in WEAK_SECRETS or len(sk) < 32:
        add("PLK-WEAK-SECRET", "CRITICAL", f"SECRET_KEY is default or < 32 chars (len={len(sk)}).",
            "Generate a 64-byte hex key via `openssl rand -hex 64`.")

    # 2. Plaintext HTTP BASE_URL
    base_url = env.get("BASE_URL", "")
    if base_url:
        u = urlparse(base_url)
        host = (u.hostname or "").lower()
        if u.scheme == "http" and host not in {"localhost", "127.0.0.1", "::1"}:
            add("PLK-HTTP-BASEURL", "HIGH", f"BASE_URL uses plaintext HTTP on '{host}'.",
                "Serve Planka behind HTTPS and set BASE_URL=https://...")

    # 3. TRUST_PROXY wildcard / boolean true
    tp = env.get("TRUST_PROXY", "").strip().lower()
    if tp in {"true", "1", "*"}:
        add("PLK-TRUST-PROXY-ALL", "HIGH", f"TRUST_PROXY='{tp}' trusts X-Forwarded-For from any client.",
            "Set TRUST_PROXY to specific reverse-proxy CIDRs or loopback.")

    # 4. Default admin password left in env
    if env.get("DEFAULT_ADMIN_PASSWORD", "").lower() in (WEAK_SECRETS - {""}) | {"demo", "admin"}:
        add("PLK-DEFAULT-ADMIN-PASS", "CRITICAL", "DEFAULT_ADMIN_PASSWORD uses a weak/default demo password.",
            "Remove DEFAULT_ADMIN_PASSWORD after bootstrap or use a strong random password.")

    # 5. DATABASE_URL plaintext/weak password or sslmode=disable on remote DB
    db_url = env.get("DATABASE_URL", "")
    if db_url:
        du = urlparse(db_url)
        dhost = (du.hostname or "").lower()
        if du.password and (du.password.lower() in WEAK_SECRETS or len(du.password) < 12):
            add("PLK-WEAK-DB-PASS", "HIGH", "DATABASE_URL contains a weak/default password.",
                "Rotate PostgreSQL credentials to a strong random password.")
        if dhost not in {"", "localhost", "127.0.0.1", "::1", "postgres", "db"} and "sslmode=disable" in db_url.lower():
            add("PLK-DB-NO-SSL", "HIGH", f"Remote DATABASE_URL host '{dhost}' disables SSL (sslmode=disable).",
                "Enable sslmode=require or verify-full for external databases.")

    # 6. OIDC debug enabled in production
    if env.get("OIDC_DEBUG", "").lower() == "true":
        add("PLK-OIDC-DEBUG", "MEDIUM", "OIDC_DEBUG=true logs OIDC tokens/claims in server output.",
            "Disable OIDC_DEBUG in production.")

    return findings


def self_test() -> int:
    insecure = """
SECRET_KEY=notsecretkey
BASE_URL=http://kanban.example.com
TRUST_PROXY=true
DEFAULT_ADMIN_PASSWORD=demo
DATABASE_URL=postgresql://postgres:password@db.remote.example.com/planka?sslmode=disable
OIDC_DEBUG=true
"""
    hardened = """
SECRET_KEY=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d7e6f5a4b3c2d1e0f9a8b
BASE_URL=https://kanban.example.com
TRUST_PROXY=127.0.0.1
DATABASE_URL=postgresql://planka:K9xR4mQ7vL2pZ8wN@db.remote.example.com/planka?sslmode=require
OIDC_DEBUG=false
"""
    f_bad = audit_env(parse_env(insecure))
    f_good = audit_env(parse_env(hardened))
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"PLANKA SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Planka .env Security Auditor")
    ap.add_argument("env_file", nargs="?", help="Path to Planka .env")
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
