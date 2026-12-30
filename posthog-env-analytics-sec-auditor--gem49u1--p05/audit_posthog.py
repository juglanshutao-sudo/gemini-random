#!/usr/bin/env python3
"""PostHog Self-Hosted Product Analytics .env Production Security Auditor."""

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
    sk = env.get("SECRET_KEY", "")
    if is_weak_secret(sk, 32):
        f.append(Finding("PH-001", "CRITICAL", "SECRET_KEY", "SECRET_KEY missing or weak (<32 chars / predictable)", "Generate >=48-char random secret via `openssl rand -hex 32`."))
    if is_truthy(env.get("DEBUG", "")):
        f.append(Finding("PH-002", "CRITICAL", "DEBUG", "DEBUG=true exposes Django tracebacks and internals in production", "Set DEBUG=false in production."))
    if is_truthy(env.get("DISABLE_SECURE_SSL_REDIRECT", "")):
        f.append(Finding("PH-003", "HIGH", "DISABLE_SECURE_SSL_REDIRECT", "HTTPS redirect disabled via DISABLE_SECURE_SSL_REDIRECT", "Remove or set DISABLE_SECURE_SSL_REDIRECT=false behind TLS."))
    if not is_truthy(env.get("IS_BEHIND_PROXY", "")):
        f.append(Finding("PH-004", "MEDIUM", "IS_BEHIND_PROXY", "IS_BEHIND_PROXY not enabled; client IP/HTTPS headers may be misread", "Set IS_BEHIND_PROXY=true behind trusted reverse proxy."))
    db = env.get("DATABASE_URL", "")
    if db:
        p = urlparse(db)
        if not p.password or is_weak_secret(unquote(p.password), 16):
            f.append(Finding("PH-005", "HIGH", "DATABASE_URL", "PostgreSQL password missing or weak", "Use a strong >=16-char PostgreSQL password."))
        _sslmodes = [v.lower() for v in parse_qs(urlparse(db).query).get("sslmode", [])]
        if not _sslmodes or _sslmodes[-1] not in ("require", "verify-ca", "verify-full"):
            f.append(Finding("PH-006", "MEDIUM", "DATABASE_URL", "DATABASE_URL lacks enforced TLS (sslmode=require/verify-full)", "Append ?sslmode=require to DATABASE_URL."))
    else:
        f.append(Finding("PH-005", "HIGH", "DATABASE_URL", "DATABASE_URL is unset", "Configure an authenticated TLS PostgreSQL DATABASE_URL."))
    redis_url = env.get("REDIS_URL", "")
    if redis_url:
        rp = urlparse(redis_url)
        if rp.scheme == "redis":
            f.append(Finding("PH-007", "MEDIUM", "REDIS_URL", "REDIS_URL uses plaintext redis:// instead of rediss://", "Enable TLS via rediss://."))
        if not rp.password or is_weak_secret(unquote(rp.password), 16):
            f.append(Finding("PH-008", "HIGH", "REDIS_URL", "REDIS_URL missing or weak password", "Set a strong >=16-char Redis password."))
    ch_pw = env.get("CLICKHOUSE_PASSWORD", "")
    if is_weak_secret(ch_pw, 16):
        f.append(Finding("PH-009", "HIGH", "CLICKHOUSE_PASSWORD", "CLICKHOUSE_PASSWORD missing or weak", "Set a strong >=16-char ClickHouse password."))
    site_url = env.get("SITE_URL", "")
    if site_url.startswith("http://"):
        f.append(Finding("PH-010", "HIGH", "SITE_URL", "SITE_URL uses insecure http:// scheme", "Serve PostHog over https://."))
    return [asdict(x) for x in f]

def run_self_test():
    edge = parse_env_text('A=abc#123 # comment\nB="val#456" # trailing\nC="esc\\"q"')
    assert edge["A"] == "abc#123" and edge["B"] == "val#456" and edge["C"] == 'esc"q'
    bad = parse_env_text("""
SECRET_KEY=changeme
DEBUG=true
DISABLE_SECURE_SSL_REDIRECT=true
IS_BEHIND_PROXY=false
DATABASE_URL=postgres://posthog:posthog@db:5432/posthog?sslmode=disable
REDIS_URL=redis://redis:6379/0
CLICKHOUSE_PASSWORD=default
SITE_URL=http://analytics.example.com
""")
    bad_ids = {x["rule_id"] for x in audit_env(bad)}
    assert len(bad_ids) == 10, f"Expected 10 rules, got {bad_ids}"
    good = parse_env_text("""
SECRET_KEY=7f9c2b8a4e1d6f0a3c5b7e9d2a4f6c8b1e3d5a7c9f0b2d4e6a8c
DEBUG=false
DISABLE_SECURE_SSL_REDIRECT=false
IS_BEHIND_PROXY=true
DATABASE_URL=postgres://ph_app:S9%23kL2!mP8qR4vW7xZ@db.internal:5432/posthog?sslmode=require
REDIS_URL=rediss://:R7$vN3!xK9pQ2mL5wT@redis.internal:6379/0
CLICKHOUSE_PASSWORD=C4!nM8@qV2xK9pL6wR
SITE_URL=https://analytics.example.com
""")
    assert audit_env(good) == [], f"Unexpected hardened findings: {audit_env(good)}"
    print("PASS: PostHog .env auditor self-test passed (insecure=10 rules, hardened=0, edge-parse=OK).")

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
