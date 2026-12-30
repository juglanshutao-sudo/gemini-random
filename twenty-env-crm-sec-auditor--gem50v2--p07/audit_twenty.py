#!/usr/bin/env python3
"""Twenty Open-Source CRM .env Production Security Auditor (Batch 50 P07)."""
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
    if is_weak_secret(env.get("APP_SECRET", ""), 32):
        add("TWNT-001", "CRITICAL", "APP_SECRET", "APP_SECRET missing or weak (<32 chars).", "Generate >=32-byte random secret.")
    if env.get("NODE_ENV", "").lower() != "production":
        add("TWNT-002", "HIGH", "NODE_ENV", "NODE_ENV is not set to production.", "Set NODE_ENV=production.")
    srv = env.get("SERVER_URL", "")
    if not srv.lower().startswith("https://"):
        add("TWNT-003", "HIGH", "SERVER_URL", "SERVER_URL missing or plaintext http://.", "Set SERVER_URL=https://crm.example.com.")
    db = env.get("PG_DATABASE_URL", "")
    if not db or db_pw_weak(db):
        add("TWNT-004", "CRITICAL", "PG_DATABASE_URL", "PG_DATABASE_URL missing or weak password.", "Use >=12-char high-entropy PostgreSQL password.")
    if db and not sslmode_ok(db):
        add("TWNT-005", "HIGH", "PG_DATABASE_URL", "PostgreSQL sslmode missing or weaker than require.", "Append ?sslmode=require.")
    redis = env.get("REDIS_URL", "")
    if not redis or not redis.lower().startswith("rediss://") or not urlparse(redis).password:
        add("TWNT-006", "HIGH", "REDIS_URL", "REDIS_URL lacks rediss:// TLS or password.", "Use rediss://:<pw>@redis:6379.")
    if env.get("IS_SIGN_UP_DISABLED", "").lower() not in ("true", "1"):
        add("TWNT-007", "MEDIUM", "IS_SIGN_UP_DISABLED", "Public CRM sign-up not disabled.", "Set IS_SIGN_UP_DISABLED=true for internal CRM.")
    if env.get("DEBUG_MODE", "").lower() in ("true", "1"):
        add("TWNT-008", "HIGH", "DEBUG_MODE", "DEBUG_MODE enabled in production.", "Set DEBUG_MODE=false.")
    if env.get("STORAGE_TYPE", "").lower() == "s3" and is_weak_secret(env.get("STORAGE_S3_SECRET_ACCESS_KEY", ""), 16):
        add("TWNT-009", "HIGH", "STORAGE_S3_SECRET_ACCESS_KEY", "S3 storage secret key missing or weak.", "Configure high-entropy S3 secret key.")
    return f

def run_self_test():
    bad = parse_env_text("""
APP_SECRET=replace_me_with_a_random_string
NODE_ENV=development
SERVER_URL=http://localhost:3000
PG_DATABASE_URL=postgres://twenty:twenty@db:5432/default?sslmode=prefer
REDIS_URL=redis://redis:6379
IS_SIGN_UP_DISABLED=false
DEBUG_MODE=true
STORAGE_TYPE=s3
STORAGE_S3_SECRET_ACCESS_KEY=12345
""")
    ids = {x["rule_id"] for x in audit_env(bad)}
    assert len(ids) == 9, ids
    good = parse_env_text("""
APP_SECRET=4e8a2c6f0b3d7a9c1e5f8b2d4a6c0e3f7b9d1a5c8e2f4b6d0a3c7e9f1b5d8a2c
NODE_ENV=production
SERVER_URL=https://crm.example.com
PG_DATABASE_URL=postgres://twenty_app:T9%23kL2!mN8xP4qR7@db.internal:5432/twenty?sslmode=require
REDIS_URL=rediss://:R6$pL2!mN8xK4qV9@redis.internal:6379/0
IS_SIGN_UP_DISABLED=true
DEBUG_MODE=false
STORAGE_TYPE=s3
STORAGE_S3_SECRET_ACCESS_KEY=S9xL2mN8pQ4rT7vW1zB5cD0eF3
""")
    assert audit_env(good) == [], audit_env(good)
    print("PASS: Twenty CRM .env auditor self-test passed (insecure=9 rules, hardened=0).")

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
