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
    return (not pw) or len(pw) < 12 or pw.lower() in ("postgres", "password", "admin", "root", "secret", "changeme", "formbricks", "appflowy", "listmonk", "activepieces")

def sslmode_ok(url: str) -> bool:
    qs = parse_qs(urlparse(url).query)
    modes = [m.lower() for m in qs.get("sslmode", [])]
    return bool(modes) and modes[-1] in ("require", "verify-ca", "verify-full")

def audit_env(text: str):
    env = parse_env(text)
    f = []
    if is_weak_secret(env.get("GOTRUE_JWT_SECRET", ""), 32):
        f.append(Finding("APFL-001", "CRITICAL", "GOTRUE_JWT_SECRET", "GOTRUE_JWT_SECRET is missing or weak (<32 chars).", "Generate >=32-char random JWT secret."))
    if is_weak_secret(env.get("GOTRUE_ADMIN_PASSWORD", ""), 14):
        f.append(Finding("APFL-002", "CRITICAL", "GOTRUE_ADMIN_PASSWORD", "Admin password is missing or weak (<14 chars).", "Set a strong >=14-char GOTRUE_ADMIN_PASSWORD."))
    if not env.get("APPFLOWY_WEB_URL", "").lower().startswith("https://"):
        f.append(Finding("APFL-003", "HIGH", "APPFLOWY_WEB_URL", "APPFLOWY_WEB_URL does not enforce https://.", "Use https:// for APPFLOWY_WEB_URL."))
    db = env.get("APPFLOWY_DATABASE_URL", "")
    db_pw = unquote(urlparse(db).password or "") if db else ""
    if not db or db_pw_weak(db_pw):
        f.append(Finding("APFL-004", "CRITICAL", "APPFLOWY_DATABASE_URL", "PostgreSQL password is missing or weak.", "Use a >=12-char random PostgreSQL password."))
    if db and not sslmode_ok(db):
        f.append(Finding("APFL-005", "HIGH", "APPFLOWY_DATABASE_URL", "PostgreSQL sslmode not in (require, verify-ca, verify-full).", "Append ?sslmode=verify-full."))
    redis = env.get("APPFLOWY_REDIS_URI", "")
    rpw = unquote(urlparse(redis).password or "") if redis else ""
    if not redis or not redis.lower().startswith("rediss://") or len(rpw) < 12 or db_pw_weak(rpw):
        f.append(Finding("APFL-006", "HIGH", "APPFLOWY_REDIS_URI", "Redis lacks TLS or strong (>=12-char) password.", "Use rediss://:strongpass@redis:6379."))
    if is_weak_secret(env.get("APPFLOWY_S3_SECRET_KEY", ""), 20):
        f.append(Finding("APFL-007", "HIGH", "APPFLOWY_S3_SECRET_KEY", "S3/MinIO secret key is missing or weak.", "Set a strong >=20-char S3 secret key."))
    if not env.get("APPFLOWY_S3_MINIO_URL", "").lower().startswith("https://"):
        f.append(Finding("APFL-008", "MEDIUM", "APPFLOWY_S3_MINIO_URL", "S3/MinIO endpoint uses plaintext http://.", "Use https:// for APPFLOWY_S3_MINIO_URL."))
    if env.get("GOTRUE_DISABLE_SIGNUP", "").lower() != "true":
        f.append(Finding("APFL-009", "MEDIUM", "GOTRUE_DISABLE_SIGNUP", "Public GoTrue signup is enabled.", "Set GOTRUE_DISABLE_SIGNUP=true for private workspaces."))
    return [asdict(x) for x in f]

def run_self_test():
    bad = """
GOTRUE_JWT_SECRET=changeme
GOTRUE_ADMIN_PASSWORD=admin
APPFLOWY_WEB_URL=http://flowy.local
APPFLOWY_DATABASE_URL=postgres://appflowy:appflowy@db:5432/af?sslmode=allow
APPFLOWY_REDIS_URI=redis://redis:6379
APPFLOWY_S3_SECRET_KEY=minioadmin
APPFLOWY_S3_MINIO_URL=http://minio:9000
GOTRUE_DISABLE_SIGNUP=false
"""
    good = """
GOTRUE_JWT_SECRET=7f6e5d4c3b2a1908f7e6d5c4b3a291807f6e5d4c3b2a1908
GOTRUE_ADMIN_PASSWORD=Adm1n!Str0ngP@ss2026
APPFLOWY_WEB_URL=https://flowy.corp.example
APPFLOWY_DATABASE_URL=postgres://af:DbStr0ngP%40ss9981!@db:5432/af?sslmode=verify-full
APPFLOWY_REDIS_URI=rediss://:R3d1sP%40ssW0rd9921!@redis:6379
APPFLOWY_S3_SECRET_KEY=S3cr3tK3y!998877665544aabb
APPFLOWY_S3_MINIO_URL=https://s3.corp.example
GOTRUE_DISABLE_SIGNUP=true
"""
    assert len(audit_env(bad)) == 9
    assert len(audit_env(good)) == 0
    print("PASS: AppFlowy Cloud .env auditor self-test passed (insecure=9, hardened=0, sslmode=allow blocked).")

def main():
    ap = argparse.ArgumentParser(description="AppFlowy Cloud .env security auditor")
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
