#!/usr/bin/env python3
"""Medusa Open-Source Headless Commerce .env Production Security Auditor."""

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
    jwt = env.get("JWT_SECRET", "")
    cookie = env.get("COOKIE_SECRET", "")
    if is_weak_secret(jwt, 32):
        f.append(Finding("MEDUSA-001", "CRITICAL", "JWT_SECRET", "JWT_SECRET missing or weak (<32 chars / default supersecret)", "Generate a unique >=32-char random JWT_SECRET."))
    if is_weak_secret(cookie, 32):
        f.append(Finding("MEDUSA-002", "CRITICAL", "COOKIE_SECRET", "COOKIE_SECRET missing or weak (<32 chars / default supersecret)", "Generate a unique >=32-char random COOKIE_SECRET."))
    if jwt and cookie and jwt == cookie:
        f.append(Finding("MEDUSA-003", "HIGH", "COOKIE_SECRET", "JWT_SECRET and COOKIE_SECRET reuse the exact same secret value", "Use distinct cryptographically random secrets for JWT and cookies."))
    if env.get("NODE_ENV", "").strip().lower() != "production":
        f.append(Finding("MEDUSA-004", "MEDIUM", "NODE_ENV", "NODE_ENV is not set to production", "Set NODE_ENV=production."))
    db = env.get("DATABASE_URL", "")
    if not db:
        f.append(Finding("MEDUSA-005", "HIGH", "DATABASE_URL", "DATABASE_URL is unset", "Set authenticated PostgreSQL DATABASE_URL."))
    else:
        p = urlparse(db)
        if not p.password or is_weak_secret(unquote(p.password), 16):
            f.append(Finding("MEDUSA-005", "HIGH", "DATABASE_URL", "DATABASE_URL password missing or weak", "Use >=16-char strong DB password."))
        _sslmodes = [v.lower() for v in parse_qs(urlparse(db).query).get("sslmode", [])]
        if not _sslmodes or _sslmodes[-1] not in ("require", "verify-ca", "verify-full"):
            f.append(Finding("MEDUSA-006", "MEDIUM", "DATABASE_URL", "DATABASE_URL missing sslmode=require", "Enforce TLS via sslmode=require."))
    redis_url = env.get("REDIS_URL", "")
    if redis_url:
        rp = urlparse(redis_url)
        if rp.scheme == "redis":
            f.append(Finding("MEDUSA-007", "MEDIUM", "REDIS_URL", "REDIS_URL uses plaintext redis://", "Use rediss:// with TLS."))
        if not rp.password or is_weak_secret(unquote(rp.password), 16):
            f.append(Finding("MEDUSA-008", "HIGH", "REDIS_URL", "REDIS_URL missing or weak password", "Use >=16-char Redis password."))
    for ck in ("STORE_CORS", "ADMIN_CORS", "AUTH_CORS"):
        cv = env.get(ck, "").strip()
        if not cv or "*" in cv or "http://" in cv:
            f.append(Finding("MEDUSA-009" if ck == "STORE_CORS" else "MEDUSA-010", "HIGH", ck, f"{ck} unset, wildcard *, or plaintext http://", f"Restrict {ck} to explicit https:// origins."))
    return [asdict(x) for x in f]

def run_self_test():
    bad = parse_env_text("""
JWT_SECRET=supersecret
COOKIE_SECRET=supersecret
NODE_ENV=development
DATABASE_URL=postgres://medusa:medusa@db:5432/medusa
REDIS_URL=redis://redis:6379
STORE_CORS=*
ADMIN_CORS=http://localhost:7001
""")
    assert len({x["rule_id"] for x in audit_env(bad)}) == 10
    good = parse_env_text("""
JWT_SECRET=3b8f1d6c9a2e4f7b0d5c8a1e3f6b9d2a4c7e0f5b8d1a3c6e
COOKIE_SECRET=8e2a5c9f1b4d7e0a3c6f9b2d5e8a1c4f7b0d3e6a9c2f5b8d
NODE_ENV=production
DATABASE_URL=postgres://medusa_app:M9%23vK3!xP7qR2wL5zT@db.internal:5432/medusa?sslmode=require
REDIS_URL=rediss://:R6$pL2!mN8xK4qV9wC@redis.internal:6379/0
STORE_CORS=https://shop.example.com
ADMIN_CORS=https://admin.example.com
AUTH_CORS=https://auth.example.com
""")
    assert audit_env(good) == [], audit_env(good)
    print("PASS: Medusa .env auditor self-test passed (insecure=10 rules, hardened=0).")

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
