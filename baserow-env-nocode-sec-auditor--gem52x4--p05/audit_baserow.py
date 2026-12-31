#!/usr/bin/env python3
"""Baserow self-hosted .env security auditor (CLI + JSON + --self-test)."""
import argparse, json, re, sys
from urllib.parse import urlparse

WEAK_SECRETS = {"", "secret", "changeme", "baserow", "password", "admin", "default", "dev", "test", "123456"}

def parse_env(text):
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = re.sub(r"^export\s+", "", k.strip())
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        else:
            v = re.sub(r"\s+#.*$", "", v).strip()
        env[k] = v
    return env

def is_weak_secret(val, min_len=32):
    low = val.strip().lower()
    if low in WEAK_SECRETS or len(val.strip()) < min_len:
        return True
    if len(set(val.strip())) < 8:
        return True
    return False

def audit_env(env):
    findings = []
    def add(rid, sev, key, msg):
        findings.append({"id": rid, "severity": sev, "key": key, "message": msg})

    # BSRW-001: SECRET_KEY
    sk = env.get("SECRET_KEY", "")
    if is_weak_secret(sk, 32):
        add("BSRW-001", "CRITICAL", "SECRET_KEY", "SECRET_KEY missing, weak, or < 32 chars (Django session/CSRF signing risk)")

    # BSRW-002: DATABASE_PASSWORD
    dbp = env.get("DATABASE_PASSWORD", "")
    if is_weak_secret(dbp, 16):
        add("BSRW-002", "CRITICAL", "DATABASE_PASSWORD", "DATABASE_PASSWORD missing or < 16 chars / low entropy")

    # BSRW-003: DATABASE_SSLMODE
    sslmode = env.get("DATABASE_SSLMODE", "").strip().lower()
    if sslmode not in ("require", "verify-ca", "verify-full"):
        add("BSRW-003", "HIGH", "DATABASE_SSLMODE", f"DATABASE_SSLMODE='{sslmode or 'unset'}' must be require, verify-ca, or verify-full")

    # BSRW-004: REDIS_PASSWORD
    rp = env.get("REDIS_PASSWORD", "")
    if is_weak_secret(rp, 16):
        add("BSRW-004", "HIGH", "REDIS_PASSWORD", "REDIS_PASSWORD missing or weak (< 16 chars)")

    # BSRW-005: BASEROW_PUBLIC_URL HTTPS
    pub = env.get("BASEROW_PUBLIC_URL", "").strip()
    pu = urlparse(pub)
    if pu.scheme.lower() != "https" or not pu.hostname or pu.username or pu.password:
        add("BSRW-005", "HIGH", "BASEROW_PUBLIC_URL", f"BASEROW_PUBLIC_URL='{pub or 'unset'}' must use https://")

    # BSRW-006: BASEROW_EXTRA_ALLOWED_HOSTS wildcard
    hosts = env.get("BASEROW_EXTRA_ALLOWED_HOSTS", "").strip()
    if any("*" in h.strip() or h.strip().startswith(".") for h in hosts.split(",") if h.strip()):
        add("BSRW-006", "HIGH", "BASEROW_EXTRA_ALLOWED_HOSTS", "Wildcard '*' in BASEROW_EXTRA_ALLOWED_HOSTS enables Host header injection")

    # BSRW-007: DEBUG / BASEROW_BACKEND_DEBUG
    for dk in ("DEBUG", "BASEROW_BACKEND_DEBUG"):
        if env.get(dk, "").strip().lower() in ("1", "true", "yes", "on"):
            add("BSRW-007", "CRITICAL", dk, f"{dk} is enabled in production (exposes stack traces and secrets)")

    # BSRW-008: BASEROW_DISABLE_PUBLIC_SIGNUPS
    if env.get("BASEROW_DISABLE_PUBLIC_SIGNUPS", "").strip().lower() not in ("true", "1", "yes"):
        add("BSRW-008", "MEDIUM", "BASEROW_DISABLE_PUBLIC_SIGNUPS", "Public user signups are not explicitly disabled")

    # BSRW-009: EMAIL_SMTP_USE_TLS
    if env.get("EMAIL_SMTP_HOST", "").strip() and env.get("EMAIL_SMTP_USE_TLS", "").strip().lower() not in ("true", "1", "yes") and env.get("EMAIL_SMTP_USE_SSL", "").strip().lower() not in ("true", "1", "yes"):
        add("BSRW-009", "MEDIUM", "EMAIL_SMTP_USE_TLS", "SMTP host configured without EMAIL_SMTP_USE_TLS=true")

    return findings

def self_test():
    insecure = parse_env("""
SECRET_KEY=baserow
DATABASE_PASSWORD=123456
DATABASE_SSLMODE=prefer
REDIS_PASSWORD=
BASEROW_PUBLIC_URL=http://tables.example.com
BASEROW_EXTRA_ALLOWED_HOSTS=*
BASEROW_BACKEND_DEBUG=true
BASEROW_DISABLE_PUBLIC_SIGNUPS=false
EMAIL_SMTP_HOST=smtp.example.com
EMAIL_SMTP_USE_TLS=false
""")
    hardened = parse_env("""
SECRET_KEY=9f8e7d6c5b4a392817263544536271809a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d
DATABASE_PASSWORD=Kx9#mP2$vL7@qR4!nW8^zT1&
DATABASE_SSLMODE=verify-full
REDIS_PASSWORD=Ry7!kM3$pQ9@vB5#nX2^wL8&
BASEROW_PUBLIC_URL=https://tables.example.com
BASEROW_EXTRA_ALLOWED_HOSTS=tables.example.com
BASEROW_BACKEND_DEBUG=false
BASEROW_DISABLE_PUBLIC_SIGNUPS=true
EMAIL_SMTP_HOST=smtp.example.com
EMAIL_SMTP_USE_TLS=true
""")
    fi = audit_env(insecure)
    fh = audit_env(hardened)
    assert len(fi) == 9, f"Expected 9 insecure findings, got {len(fi)}: {fi}"
    assert len(fh) == 0, f"Expected 0 hardened findings, got {len(fh)}: {fh}"
    print(f"BASEROW_SELF_TEST PASS: insecure={len(fi)} hardened={len(fh)}")

def main():
    ap = argparse.ArgumentParser(description="Baserow .env security auditor")
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.env_file:
        ap.error("Provide an .env file or --self-test")
    with open(args.env_file, "r", encoding="utf-8") as f:
        res = audit_env(parse_env(f.read()))
    if args.json:
        print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    else:
        for item in res:
            print(f"[{item['severity']}] {item['id']} ({item['key']}): {item['message']}")
        print(f"Total findings: {len(res)}")

if __name__ == "__main__":
    main()
