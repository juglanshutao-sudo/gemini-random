#!/usr/bin/env python3
"""
P07: Linkwarden Self-Hosted Bookmark Archiver (.env) Security Auditor
Batch: 20261231-gem-56b8 (gem56b8)
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

WEAK_SECRETS = {"", "very_sensitive_secret", "changeme", "secret", "linkwarden", "password", "123456"}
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

    # 1. Weak NEXTAUTH_SECRET
    ns = env.get("NEXTAUTH_SECRET", "")
    if ns.lower() in WEAK_SECRETS or len(ns) < 32:
        add("LKW-WEAK-NEXTAUTH-SECRET", "CRITICAL", f"NEXTAUTH_SECRET is default or < 32 chars (len={len(ns)}).",
            "Generate a >= 32-byte random secret (`openssl rand -base64 32`).")

    # 2. Plaintext HTTP NEXTAUTH_URL
    nurl = env.get("NEXTAUTH_URL", "")
    if nurl:
        u = urlparse(nurl)
        if u.scheme == "http" and (u.hostname or "").lower() not in LOOPBACK:
            add("LKW-HTTP-NEXTAUTH-URL", "HIGH", f"NEXTAUTH_URL uses plaintext HTTP ('{nurl}').",
                "Serve Linkwarden behind HTTPS and set NEXTAUTH_URL=https://.../api/v1/auth.")

    # 3. Public registration enabled (NEXT_PUBLIC_DISABLE_REGISTRATION != true)
    if env.get("NEXT_PUBLIC_DISABLE_REGISTRATION", "false").lower() != "true":
        add("LKW-OPEN-REGISTRATION", "HIGH", "NEXT_PUBLIC_DISABLE_REGISTRATION is not 'true', allowing public signups.",
            "Set NEXT_PUBLIC_DISABLE_REGISTRATION=true for private deployments.")

    # 4. Weak DATABASE_URL password or sslmode=disable on remote DB
    db = env.get("DATABASE_URL", "")
    if db:
        try:
            du = urlparse(db)
        except ValueError:
            add("LKW-INVALID-DB-URL", "MEDIUM", "DATABASE_URL could not be parsed (check URL-encoding of password).",
                "Percent-encode special characters in DATABASE_URL.")
            du = None
        if du is not None:
            dhost = (du.hostname or "").lower()
            if du.password and (du.password.lower() in WEAK_SECRETS or len(du.password) < 12):
                add("LKW-WEAK-DB-PASS", "CRITICAL", "DATABASE_URL contains a weak/short password (< 12 chars).",
                    "Use a >= 16-char random PostgreSQL password.")
            if dhost not in {"", "localhost", "127.0.0.1", "::1", "postgres", "db"}:
                dbl = db.lower()
                if "sslmode=disable" in dbl or not any(m in dbl for m in ("sslmode=require", "sslmode=verify-ca", "sslmode=verify-full")):
                    add("LKW-DB-NO-SSL", "HIGH", f"Remote DATABASE_URL host '{dhost}' disables or omits strict TLS sslmode.",
                        "Use sslmode=require or verify-full for external PostgreSQL.")

    # 5. Weak MEILI_MASTER_KEY if Meilisearch configured
    if env.get("MEILI_HOST"):
        mk = env.get("MEILI_MASTER_KEY", "")
        if mk.lower() in WEAK_SECRETS or len(mk) < 16:
            add("LKW-WEAK-MEILI-KEY", "HIGH", "MEILI_MASTER_KEY is missing, default, or < 16 chars.",
                "Set MEILI_MASTER_KEY to a >= 32-char random key.")

    # 6. Browserless/archiver SSRF guard: ignore HTTPS errors enabled
    if env.get("IGNORE_HTTPS_ERRORS", "false").lower() == "true":
        add("LKW-IGNORE-TLS-ERRORS", "MEDIUM", "IGNORE_HTTPS_ERRORS=true disables TLS certificate validation during archival.",
            "Set IGNORE_HTTPS_ERRORS=false unless strictly required for trusted internal certs.")

    return findings


def self_test() -> int:
    insecure = '''
NEXTAUTH_SECRET=VERY_SENSITIVE_SECRET
NEXTAUTH_URL="http://links.example.com/api/v1/auth" # inline
NEXT_PUBLIC_DISABLE_REGISTRATION=false
DATABASE_URL=postgresql://postgres:password@db.remote.example.com:5432/linkwarden?sslmode=disable
MEILI_HOST=http://meilisearch:7700
MEILI_MASTER_KEY=short
IGNORE_HTTPS_ERRORS=true
'''
    hardened = '''
NEXTAUTH_SECRET=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d
NEXTAUTH_URL=https://links.example.com/api/v1/auth
NEXT_PUBLIC_DISABLE_REGISTRATION=true
DATABASE_URL=postgresql://linkwarden:K9xR4mQ7vL2pZ8wN@db.remote.example.com:5432/linkwarden?sslmode=require
MEILI_HOST=http://meilisearch:7700
MEILI_MASTER_KEY=R7vL2pZ8wN5yB3cD6fG1hJ0kL9mQ4xK8
IGNORE_HTTPS_ERRORS=false
'''
    f_bad = audit_env(parse_env(insecure))
    f_good = audit_env(parse_env(hardened))
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"LINKWARDEN SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Linkwarden .env Security Auditor")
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
