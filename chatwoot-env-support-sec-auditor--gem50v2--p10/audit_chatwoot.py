#!/usr/bin/env python3
"""Chatwoot Open-Source Support Platform .env Production Security Auditor (Batch 50 P10)."""
import argparse, json, pathlib, sys
from urllib.parse import urlparse, unquote, parse_qs

def parse_env_text(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if (len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"')):
            v = v[1:-1]
        else:
            if " #" in v:
                v = v.split(" #", 1)[0].strip()
        env[k] = v
    return env

def is_weak_secret(val: str, min_len: int = 32) -> bool:
    if not val or len(val) < min_len:
        return True
    low = val.lower()
    bad = ("changeme", "secret", "example", "replace", "default", "password", "123456", "test", "your_")
    if any(b in low for b in bad):
        return True
    return len(set(val)) < 8

def sslmode_ok(url: str) -> bool:
    qs = parse_qs(urlparse(url).query)
    modes = [m.lower() for m in qs.get("sslmode", [])]
    return bool(modes) and modes[-1] in ("require", "verify-ca", "verify-full")

def db_pw_weak(url: str) -> bool:
    p = urlparse(url)
    pw = unquote(p.password or "")
    return len(pw) < 12 or pw.lower() in ("postgres", "password", "admin", "docmost", "penpot", "twenty", "chatwoot", "123456")


def audit_env(env: dict) -> list:
    f = []
    def add(rid, sev, key, msg, rem):
        f.append({"rule_id": rid, "severity": sev, "key": key, "message": msg, "remediation": rem})
    if is_weak_secret(env.get("SECRET_KEY_BASE", ""), 64):
        add("CW-001", "CRITICAL", "SECRET_KEY_BASE", "SECRET_KEY_BASE missing or <64 chars.", "Generate via openssl rand -hex 64.")
    if env.get("RAILS_ENV", "").lower() != "production":
        add("CW-002", "HIGH", "RAILS_ENV", "RAILS_ENV is not production.", "Set RAILS_ENV=production.")
    if env.get("FORCE_SSL", "").lower() not in ("true", "1"):
        add("CW-003", "HIGH", "FORCE_SSL", "FORCE_SSL not enabled.", "Set FORCE_SSL=true in production.")
    fe = env.get("FRONTEND_URL", "")
    if not fe.lower().startswith("https://"):
        add("CW-004", "HIGH", "FRONTEND_URL", "FRONTEND_URL missing or plaintext http://.", "Set FRONTEND_URL=https://support.example.com.")
    db = env.get("DATABASE_URL", "")
    if not db or db_pw_weak(db):
        add("CW-005", "CRITICAL", "DATABASE_URL", "DATABASE_URL missing or weak password.", "Use >=12-char strong PostgreSQL password.")
    if db and not sslmode_ok(db):
        add("CW-006", "HIGH", "DATABASE_URL", "PostgreSQL sslmode missing or weaker than require.", "Append ?sslmode=require.")
    redis = env.get("REDIS_URL", "")
    rpw = env.get("REDIS_PASSWORD", "") or (urlparse(redis).password or "")
    if not redis or not redis.lower().startswith("rediss://") or len(rpw) < 12:
        add("CW-007", "HIGH", "REDIS_URL", "Redis lacks rediss:// TLS or strong password.", "Use rediss:// with >=12-char password.")
    if env.get("ENABLE_ACCOUNT_SIGNUP", "").lower() in ("true", "1"):
        add("CW-008", "MEDIUM", "ENABLE_ACCOUNT_SIGNUP", "Public account signup enabled.", "Set ENABLE_ACCOUNT_SIGNUP=false.")
    if env.get("ACTIVE_RECORD_ENCRYPTION_PRIMARY_KEY", "") == "" or is_weak_secret(env.get("ACTIVE_RECORD_ENCRYPTION_PRIMARY_KEY", ""), 32):
        add("CW-009", "HIGH", "ACTIVE_RECORD_ENCRYPTION_PRIMARY_KEY", "ActiveRecord encryption primary key missing or weak.", "Generate >=32-char random key.")
    return f

def run_self_test():
    bad = parse_env_text("""
SECRET_KEY_BASE=replace_with_lengthy_secure_hex
RAILS_ENV=development
FORCE_SSL=false
FRONTEND_URL=http://0.0.0.0:3000
DATABASE_URL=postgres://chatwoot:chatwoot@postgres:5432/chatwoot?sslmode=disable
REDIS_URL=redis://redis:6379
ENABLE_ACCOUNT_SIGNUP=true
ACTIVE_RECORD_ENCRYPTION_PRIMARY_KEY=short
""")
    ids = {x["rule_id"] for x in audit_env(bad)}
    assert len(ids) == 9, ids
    good = parse_env_text("""
SECRET_KEY_BASE=1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f
RAILS_ENV=production
FORCE_SSL=true
FRONTEND_URL=https://support.example.com
DATABASE_URL=postgres://cw_app:C9%23vK3!xP7qR2wL5@db.internal:5432/chatwoot?sslmode=require
REDIS_URL=rediss://:R6$pL2!mN8xK4qV9@redis.internal:6379/0
ENABLE_ACCOUNT_SIGNUP=false
ACTIVE_RECORD_ENCRYPTION_PRIMARY_KEY=8f2a4c6e0b3d7a9c1e5f8b2d4a6c0e3f7b9d1a5c
""")
    assert audit_env(good) == [], audit_env(good)
    print("PASS: Chatwoot .env auditor self-test passed (insecure=9 rules, hardened=0).")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test(); return 0
    if not args.env_file:
        ap.print_help(); return 2
    res = audit_env(parse_env_text(pathlib.Path(args.env_file).read_text(encoding="utf-8")))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 1 if any(x["severity"] in ("CRITICAL", "HIGH") for x in res) else 0

if __name__ == "__main__":
    sys.exit(main())
