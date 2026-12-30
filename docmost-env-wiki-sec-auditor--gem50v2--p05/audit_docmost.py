#!/usr/bin/env python3
"""Docmost Self-Hosted Wiki .env Production Security Auditor (Batch 50 P05)."""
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
        add("DOCM-001", "CRITICAL", "APP_SECRET", "Missing or weak APP_SECRET (<32 chars or placeholder).", "Generate >=32-byte random hex via openssl rand -hex 32.")
    app_url = env.get("APP_URL", "")
    if not app_url.lower().startswith("https://"):
        add("DOCM-002", "HIGH", "APP_URL", "APP_URL missing or uses plaintext http://.", "Set APP_URL=https://wiki.example.com.")
    db = env.get("DATABASE_URL", "")
    if not db or db_pw_weak(db):
        add("DOCM-003", "CRITICAL", "DATABASE_URL", "DATABASE_URL missing or uses weak PostgreSQL password.", "Use >=12-char high-entropy password.")
    if db and not sslmode_ok(db):
        add("DOCM-004", "HIGH", "DATABASE_URL", "PostgreSQL sslmode missing or weaker than require.", "Append ?sslmode=require (or verify-full).")
    redis = env.get("REDIS_URL", "")
    if not redis or not redis.lower().startswith("rediss://") or not urlparse(redis).password:
        add("DOCM-005", "HIGH", "REDIS_URL", "REDIS_URL lacks TLS (rediss://) or password authentication.", "Use rediss://:<strong_pw>@host:6379/0.")
    if env.get("DISABLE_TELEMETRY", "").lower() not in ("true", "1"):
        add("DOCM-006", "LOW", "DISABLE_TELEMETRY", "Telemetry not explicitly disabled for private wiki.", "Set DISABLE_TELEMETRY=true if air-gapped.")
    if env.get("STORAGE_DRIVER", "").lower() == "s3":
        if is_weak_secret(env.get("AWS_S3_SECRET_ACCESS_KEY", ""), 16):
            add("DOCM-007", "HIGH", "AWS_S3_SECRET_ACCESS_KEY", "S3 storage enabled with weak/missing secret key.", "Provision dedicated IAM secret >=16 chars.")
        ep = env.get("AWS_S3_ENDPOINT", "")
        if ep and ep.lower().startswith("http://"):
            add("DOCM-008", "HIGH", "AWS_S3_ENDPOINT", "S3 endpoint uses plaintext http://.", "Switch AWS_S3_ENDPOINT to https://.")
    if env.get("MAIL_DRIVER", "").lower() == "smtp" and env.get("SMTP_SECURE", "").lower() not in ("true", "1"):
        add("DOCM-009", "MEDIUM", "SMTP_SECURE", "SMTP enabled without TLS (SMTP_SECURE=true).", "Enable SMTP_SECURE=true.")
    return f

def run_self_test():
    bad = parse_env_text("""
APP_SECRET=REPLACE_WITH_LONG_SECRET
APP_URL=http://wiki.local:3000
DATABASE_URL=postgresql://docmost:docmost@db:5432/docmost?sslmode=prefer
REDIS_URL=redis://redis:6379
STORAGE_DRIVER=s3
AWS_S3_SECRET_ACCESS_KEY=short
AWS_S3_ENDPOINT=http://minio:9000
MAIL_DRIVER=smtp
SMTP_SECURE=false
""")
    ids = {x["rule_id"] for x in audit_env(bad)}
    assert len(ids) == 9, ids
    good = parse_env_text("""
APP_SECRET=9f3a7c1e5b8d2a4f6c0e9b3d7a1f5c8e2b4d6a0c9e1f3b5d7a2c4e6f8a0b1c2d
APP_URL=https://wiki.example.com
DATABASE_URL=postgresql://docmost_app:M9%23vK3!xP7qR2wL5@db.internal:5432/docmost?sslmode=require
REDIS_URL=rediss://:R6$pL2!mN8xK4qV9@redis.internal:6379/0
DISABLE_TELEMETRY=true
STORAGE_DRIVER=s3
AWS_S3_SECRET_ACCESS_KEY=K9xL2mN8pQ4rT7vW1zB5cD0eF3
AWS_S3_ENDPOINT=https://s3.internal.example.com
MAIL_DRIVER=smtp
SMTP_SECURE=true
""")
    assert audit_env(good) == [], audit_env(good)
    print("PASS: Docmost .env auditor self-test passed (insecure=9 rules, hardened=0, sslmode=prefer blocked).")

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
