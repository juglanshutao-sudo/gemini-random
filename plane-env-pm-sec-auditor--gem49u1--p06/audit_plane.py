#!/usr/bin/env python3
"""Plane Open-Source Project Management .env Production Security Auditor."""

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from urllib.parse import unquote, urlparse, parse_qs

WEAK_SECRETS = {
    "secret", "changeme", "password", "admin", "default", "dev", "test",
    "supersecret", "mysecret", "replace_me", "your_secret_here", "123456",
    "postgres", "posthog", "plane", "medusa", "hoppscotch",
}

@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str

def parse_env_text(text: str) -> dict[str, str]:
    env: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if len(v) >= 1 and v[0] in ("'", '"'):
            q = v[0]
            out = []
            i = 1
            while i < len(v):
                ch = v[i]
                if q == '"' and ch == "\\" and i + 1 < len(v):
                    out.append(v[i + 1]); i += 2; continue
                if ch == q:
                    break
                out.append(ch); i += 1
            v = "".join(out)
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        env[k] = v
    return env

def is_weak_secret(val: str, min_len: int = 24) -> bool:
    s = (val or "").strip()
    if len(s) < min_len:
        return True
    low = s.lower()
    if low in WEAK_SECRETS or any(tok in low for tok in ("changeme", "replace_me", "example", "your_secret")):
        return True
    if len(set(s)) < 6:
        return True
    if s.isdigit() or "1234567890" in low or "abcdefghij" in low:
        return True
    return False

def is_truthy(val: str) -> bool:
    return (val or "").strip().lower() in ("1", "true", "yes", "on")

def is_falsy(val: str) -> bool:
    return (val or "").strip().lower() in ("0", "false", "no", "off")


def audit_env(env: dict[str, str]) -> list[dict]:
    f: list[Finding] = []
    if is_weak_secret(env.get("SECRET_KEY", ""), 32):
        f.append(Finding("PLANE-001", "CRITICAL", "SECRET_KEY", "SECRET_KEY missing or weak (<32 chars)", "Generate a >=48-char random Django SECRET_KEY."))
    if is_truthy(env.get("DEBUG", "")):
        f.append(Finding("PLANE-002", "CRITICAL", "DEBUG", "DEBUG=1/true leaks stack traces and environment variables", "Set DEBUG=0 in production."))
    db = env.get("DATABASE_URL", "")
    if not db:
        f.append(Finding("PLANE-003", "HIGH", "DATABASE_URL", "DATABASE_URL is unset", "Configure PostgreSQL DATABASE_URL with strong credentials and TLS."))
    else:
        p = urlparse(db)
        if not p.password or is_weak_secret(unquote(p.password), 16):
            f.append(Finding("PLANE-003", "HIGH", "DATABASE_URL", "PostgreSQL password missing or weak", "Use a >=16-char high-entropy database password."))
        _sslmodes = [v.lower() for v in parse_qs(urlparse(db).query).get("sslmode", [])]
        if not _sslmodes or _sslmodes[-1] not in ("require", "verify-ca", "verify-full"):
            f.append(Finding("PLANE-004", "MEDIUM", "DATABASE_URL", "DATABASE_URL lacks TLS enforcement (sslmode=require)", "Append ?sslmode=require."))
    redis_url = env.get("REDIS_URL", "")
    if redis_url:
        rp = urlparse(redis_url)
        if rp.scheme == "redis":
            f.append(Finding("PLANE-005", "MEDIUM", "REDIS_URL", "REDIS_URL uses plaintext redis://", "Upgrade to rediss:// TLS."))
        if not rp.password or is_weak_secret(unquote(rp.password), 16):
            f.append(Finding("PLANE-006", "HIGH", "REDIS_URL", "REDIS_URL missing or weak password", "Set a strong >=16-char Redis password."))
    s3_key = env.get("AWS_SECRET_ACCESS_KEY", "").strip() or env.get("MINIO_ROOT_PASSWORD", "").strip()
    s3_name = "AWS_SECRET_ACCESS_KEY" if env.get("AWS_SECRET_ACCESS_KEY", "").strip() else "MINIO_ROOT_PASSWORD"
    if is_weak_secret(s3_key, 16):
        f.append(Finding("PLANE-007", "HIGH", s3_name, "Object storage secret key missing or weak", "Use a strong >=16-char S3/MinIO secret key."))
    cors = env.get("CORS_ALLOWED_ORIGINS", "").strip()
    if any(o.strip() == "*" or o.strip().lower().startswith("http://") for o in cors.split(",") if o.strip()):
        f.append(Finding("PLANE-008", "HIGH", "CORS_ALLOWED_ORIGINS", "CORS_ALLOWED_ORIGINS uses wildcard * or plaintext http://", "Restrict CORS_ALLOWED_ORIGINS to explicit https:// domains."))
    if env.get("WEB_URL", "").startswith("http://"):
        f.append(Finding("PLANE-009", "HIGH", "WEB_URL", "WEB_URL uses insecure http://", "Serve Plane over https://."))
    return [asdict(x) for x in f]

def run_self_test():
    edge = parse_env_text('K=foo#bar # cmt\nQ="x#y" # cmt')
    assert edge["K"] == "foo#bar" and edge["Q"] == "x#y"
    bad = parse_env_text("""
SECRET_KEY=plane
DEBUG=1
DATABASE_URL=postgresql://plane:plane@db:5432/plane
REDIS_URL=redis://redis:6379/0
MINIO_ROOT_PASSWORD=minioadmin
CORS_ALLOWED_ORIGINS=*
WEB_URL=http://plane.example.com
""")
    assert len({x["rule_id"] for x in audit_env(bad)}) == 9
    good = parse_env_text("""
SECRET_KEY=9d4a6f2e8b1c7a3f5d0e9c2b4a6f8e1d3c5b7a9f0e2d4c6b8a
DEBUG=0
DATABASE_URL=postgresql://plane_usr:P8%23kM3!vQ9xL2wR5zT@db.internal:5432/plane?sslmode=require
REDIS_URL=rediss://:R4$nV7!mK2pQ9xL6wB@redis.internal:6379/0
AWS_SECRET_ACCESS_KEY=S3!kP9@mV4xN7qL2wR8zC
CORS_ALLOWED_ORIGINS=https://plane.example.com
WEB_URL=https://plane.example.com
""")
    assert audit_env(good) == [], audit_env(good)
    print("PASS: Plane .env auditor self-test passed (insecure=9 rules, hardened=0, edge-parse=OK).")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test(); return 0
    if not args.env_file:
        ap.print_help(); return 2
    with open(args.env_file, encoding="utf-8") as fh:
        res = audit_env(parse_env_text(fh.read()))
    print(json.dumps({"findings": res, "count": len(res)}, indent=2, ensure_ascii=False))
    return 1 if res else 0

if __name__ == "__main__":
    sys.exit(main())
