#!/usr/bin/env python3
"""Hoppscotch Open-Source API Platform .env Production Security Auditor."""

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
    enc = env.get("DATA_ENCRYPTION_KEY", "")
    if is_weak_secret(jwt, 32):
        f.append(Finding("HOPP-001", "CRITICAL", "JWT_SECRET", "JWT_SECRET missing or weak (<32 chars)", "Generate >=48-char random JWT_SECRET."))
    if not re.fullmatch(r"[0-9a-fA-F]{32}|[0-9a-fA-F]{64}|[A-Za-z0-9+/=_-]{32,}", enc) or is_weak_secret(enc, 32):
        f.append(Finding("HOPP-002", "CRITICAL", "DATA_ENCRYPTION_KEY", "DATA_ENCRYPTION_KEY missing, weak, or <32 bytes", "Provide a high-entropy 32-byte encryption key."))
    if jwt and enc and jwt == enc:
        f.append(Finding("HOPP-003", "HIGH", "DATA_ENCRYPTION_KEY", "DATA_ENCRYPTION_KEY reuses JWT_SECRET", "Separate signing and data-encryption keys."))
    db = env.get("DATABASE_URL", "")
    if not db:
        f.append(Finding("HOPP-004", "HIGH", "DATABASE_URL", "DATABASE_URL is unset", "Configure PostgreSQL DATABASE_URL with TLS."))
    else:
        p = urlparse(db)
        if not p.password or is_weak_secret(unquote(p.password), 16):
            f.append(Finding("HOPP-004", "HIGH", "DATABASE_URL", "PostgreSQL password missing or weak", "Use a strong >=16-char DB password."))
        _sslmodes = [v.lower() for v in parse_qs(urlparse(db).query).get("sslmode", [])]
        if not _sslmodes or _sslmodes[-1] not in ("require", "verify-ca", "verify-full"):
            f.append(Finding("HOPP-005", "MEDIUM", "DATABASE_URL", "DATABASE_URL missing sslmode=require", "Append ?sslmode=require."))
    if not is_truthy(env.get("ALLOW_SECURE_COOKIES", "")):
        f.append(Finding("HOPP-006", "HIGH", "ALLOW_SECURE_COOKIES", "ALLOW_SECURE_COOKIES is not true; auth cookies may travel over HTTP", "Set ALLOW_SECURE_COOKIES=true in HTTPS production."))
    origins = env.get("WHITELISTED_ORIGINS", "").strip()
    if not origins or "*" in origins or "http://" in origins:
        f.append(Finding("HOPP-007", "HIGH", "WHITELISTED_ORIGINS", "WHITELISTED_ORIGINS unset, wildcard *, or contains plaintext http://", "List only explicit https:// origins."))
    for url_key in ("VITE_BASE_URL", "VITE_ADMIN_URL"):
        uv = env.get(url_key, "").strip()
        if uv.startswith("http://"):
            f.append(Finding("HOPP-008" if url_key == "VITE_BASE_URL" else "HOPP-009", "HIGH", url_key, f"{url_key} uses plaintext http://", f"Use https:// for {url_key}."))
    return [asdict(x) for x in f]

def run_self_test():
    bad = parse_env_text("""
JWT_SECRET=secret
DATA_ENCRYPTION_KEY=secret
DATABASE_URL=postgresql://hopp:hopp@db:5432/hoppscotch
ALLOW_SECURE_COOKIES=false
WHITELISTED_ORIGINS=http://localhost:3000,*
VITE_BASE_URL=http://hopp.example.com
VITE_ADMIN_URL=http://admin.hopp.example.com
""")
    assert len({x["rule_id"] for x in audit_env(bad)}) == 9
    good = parse_env_text("""
JWT_SECRET=4e9c1b7a3d6f0e2c8a5b1d4f7e9c2a6b8d0f3e5a7c9b1d4e
DATA_ENCRYPTION_KEY=a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90
DATABASE_URL=postgresql://hopp_app:H7%23kN2!mQ9xL4pR8wT@db.internal:5432/hoppscotch?sslmode=require
ALLOW_SECURE_COOKIES=true
WHITELISTED_ORIGINS=https://hopp.example.com,https://admin.hopp.example.com
VITE_BASE_URL=https://hopp.example.com
VITE_ADMIN_URL=https://admin.hopp.example.com
""")
    assert audit_env(good) == [], audit_env(good)
    print("PASS: Hoppscotch .env auditor self-test passed (insecure=9 rules, hardened=0).")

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
