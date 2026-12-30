#!/usr/bin/env python3
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from urllib.parse import urlparse, parse_qs, unquote

@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str

def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        elif " #" in v:
            v = v.split(" #", 1)[0].strip()
        env[k] = v
    return env

def is_weak_secret(val: str, min_len: int = 32) -> bool:
    if not val or len(val) < min_len:
        return True
    lo = val.lower()
    if lo in ("changeme", "secret", "password", "default", "example", "test", "123456", "replace"):
        return True
    if any(b in lo for b in ("changeme", "replace_me", "your_secret", "example_secret", "12345678", "password123")):
        return True
    if len(set(val)) < 8:
        return True
    return False

def db_pw_weak(pw: str) -> bool:
    return (not pw) or len(pw) < 12 or any(w in pw.lower() for w in ("postgres", "password", "changeme", "formbricks", "123456"))

def sslmode_ok(url: str) -> bool:
    qs = parse_qs(urlparse(url).query)
    modes = [m.lower() for m in qs.get("sslmode", [])]
    return bool(modes) and modes[-1] in ("require", "verify-ca", "verify-full")

def audit_env(text: str):
    env = parse_env(text)
    f = []
    if is_weak_secret(env.get("NEXTAUTH_SECRET", ""), 32):
        f.append(Finding("FBRK-001", "CRITICAL", "NEXTAUTH_SECRET", "NEXTAUTH_SECRET is missing or weak (<32 chars).", "Generate >=32-byte random hex secret."))
    if is_weak_secret(env.get("ENCRYPTION_KEY", ""), 32):
        f.append(Finding("FBRK-002", "CRITICAL", "ENCRYPTION_KEY", "ENCRYPTION_KEY is missing or weak (<32 chars).", "Generate 32-byte random hex key."))
    if is_weak_secret(env.get("CRON_SECRET", ""), 24):
        f.append(Finding("FBRK-003", "HIGH", "CRON_SECRET", "CRON_SECRET is missing or weak.", "Set >=24-char random CRON_SECRET."))
    url = env.get("WEBAPP_URL", "")
    if not url.lower().startswith("https://"):
        f.append(Finding("FBRK-004", "HIGH", "WEBAPP_URL", "WEBAPP_URL does not enforce https://.", "Set WEBAPP_URL=https://surveys.example.com."))
    db = env.get("DATABASE_URL", "")
    db_pw = unquote(urlparse(db).password or "") if db else ""
    if not db or db_pw_weak(db_pw):
        f.append(Finding("FBRK-005", "CRITICAL", "DATABASE_URL", "PostgreSQL password is missing or weak.", "Use a >=12-char random DB password."))
    if db and not sslmode_ok(db):
        f.append(Finding("FBRK-006", "HIGH", "DATABASE_URL", "PostgreSQL sslmode is not in (require, verify-ca, verify-full).", "Append ?sslmode=verify-full to DATABASE_URL."))
    redis = env.get("REDIS_URL", "")
    rpw = unquote(urlparse(redis).password or "") if redis else ""
    if not redis or not redis.lower().startswith("rediss://") or len(rpw) < 12 or db_pw_weak(rpw):
        f.append(Finding("FBRK-007", "HIGH", "REDIS_URL", "Redis lacks TLS (rediss://) or strong (>=12-char) password.", "Use rediss://:strongpass@redis:6379."))
    if env.get("EMAIL_AUTH_DISABLED", "").lower() != "1" and env.get("SIGNUP_DISABLED", "").lower() not in ("1", "true"):
        f.append(Finding("FBRK-008", "MEDIUM", "SIGNUP_DISABLED", "Public account signup is enabled.", "Set SIGNUP_DISABLED=1 for private deployments."))
    if env.get("SMTP_SECURE_ENABLED", "").lower() not in ("1", "true"):
        f.append(Finding("FBRK-009", "MEDIUM", "SMTP_SECURE_ENABLED", "SMTP TLS is not enabled.", "Set SMTP_SECURE_ENABLED=1."))
    return [asdict(x) for x in f]

def run_self_test():
    bad = """
NEXTAUTH_SECRET=short
ENCRYPTION_KEY=changeme
CRON_SECRET=123
WEBAPP_URL=http://surveys.local
DATABASE_URL=postgresql://formbricks:formbricks@db:5432/fb?sslmode=prefer
REDIS_URL=redis://redis:6379
SIGNUP_DISABLED=0
PASSWORD_RESET_DISABLED=0
SMTP_SECURE_ENABLED=0
"""
    good = """
NEXTAUTH_SECRET=8a7b6c5d4e3f2a1b0c9d8e7f6a5b4c3d2e1f0a9b8c7d6e5f
ENCRYPTION_KEY=1f2e3d4c5b6a79887766554433221100aabbccddeeff9988
CRON_SECRET=9a8b7c6d5e4f3a2b1c0d9e8f7a6b
WEBAPP_URL=https://surveys.corp.example
DATABASE_URL=postgresql://fb:Str0ngDbP@ss9921!@db:5432/fb?sslmode=verify-full
REDIS_URL=rediss://:R3d1sStr0ngP@ss88!@redis:6379
SIGNUP_DISABLED=1
SMTP_SECURE_ENABLED=1
"""
    b_res = audit_env(bad)
    g_res = audit_env(good)
    assert len(b_res) == 9, f"Expected 9, got {len(b_res)}"
    assert len(g_res) == 0, f"Expected 0, got {g_res}"
    print("PASS: Formbricks .env auditor self-test passed (insecure=9, hardened=0, sslmode=prefer blocked).")

def main():
    ap = argparse.ArgumentParser(description="Formbricks .env security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        run_self_test(); return 0
    with open(args.file, encoding="utf-8") as fh:
        res = audit_env(fh.read())
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 1 if any(r["severity"] in ("CRITICAL", "HIGH") for r in res) else 0

if __name__ == "__main__":
    sys.exit(main())
