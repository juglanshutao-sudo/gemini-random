#!/usr/bin/env python3
"""Penpot Open-Source Design Platform .env Production Security Auditor (Batch 50 P06)."""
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
    if is_weak_secret(env.get("PENPOT_SECRET_KEY", ""), 32):
        add("PENP-001", "CRITICAL", "PENPOT_SECRET_KEY", "PENPOT_SECRET_KEY missing or weak (<32 chars).", "Generate random >=64-char secret key.")
    uri = env.get("PENPOT_PUBLIC_URI", "")
    if not uri.lower().startswith("https://"):
        add("PENP-002", "HIGH", "PENPOT_PUBLIC_URI", "PENPOT_PUBLIC_URI missing or plaintext http://.", "Set PENPOT_PUBLIC_URI=https://design.example.com.")
    db_pw = env.get("PENPOT_DATABASE_PASSWORD", "")
    if len(db_pw) < 12 or db_pw.lower() in ("penpot", "postgres", "password"):
        add("PENP-003", "CRITICAL", "PENPOT_DATABASE_PASSWORD", "Weak or default PENPOT_DATABASE_PASSWORD.", "Use >=12-char high-entropy password.")
    db_uri = env.get("PENPOT_DATABASE_URI", "")
    if not db_uri or not sslmode_ok(db_uri):
        add("PENP-004", "HIGH", "PENPOT_DATABASE_URI", "PENPOT_DATABASE_URI lacks sslmode=require/verify-ca/verify-full.", "Append ?sslmode=require to PENPOT_DATABASE_URI.")
    redis = env.get("PENPOT_REDIS_URI", "")
    if not redis or not redis.lower().startswith("rediss://") or not urlparse(redis).password:
        add("PENP-005", "HIGH", "PENPOT_REDIS_URI", "PENPOT_REDIS_URI lacks rediss:// TLS or password.", "Use rediss://:<strong_pw>@redis:6379/0.")
    flag_tokens = env.get("PENPOT_FLAGS", "").lower().split()
    reg_state = None
    for tok in flag_tokens:
        if tok in ("enable-registration", "disable-registration"):
            reg_state = tok
    if reg_state == "enable-registration":
        add("PENP-006", "MEDIUM", "PENPOT_FLAGS", "Public registration enabled in PENPOT_FLAGS.", "Use disable-registration for private teams.")
    if "disable-secure-session-cookies" in flag_tokens:
        add("PENP-007", "HIGH", "PENPOT_FLAGS", "Secure session cookies explicitly disabled.", "Remove disable-secure-session-cookies in production.")
    if env.get("PENPOT_TELEMETRY_ENABLED", "true").lower() in ("true", "1"):
        add("PENP-008", "LOW", "PENPOT_TELEMETRY_ENABLED", "Telemetry enabled in production.", "Set PENPOT_TELEMETRY_ENABLED=false.")
    return f

def run_self_test():
    bad = parse_env_text("""
PENPOT_SECRET_KEY=my-insecure-secret
PENPOT_PUBLIC_URI=http://localhost:9001
PENPOT_DATABASE_PASSWORD=penpot
PENPOT_DATABASE_URI=postgresql://penpot-postgres/penpot?sslmode=allow
PENPOT_REDIS_URI=redis://penpot-redis/0
PENPOT_FLAGS=enable-registration disable-secure-session-cookies
PENPOT_TELEMETRY_ENABLED=true
""")
    ids = {x["rule_id"] for x in audit_env(bad)}
    assert len(ids) == 8, ids
    good = parse_env_text("""
PENPOT_SECRET_KEY=7a4c9e1b3d6f8a2c5e0b4d7f9a1c3e6b8d0f2a5c7e9b1d4f6a8c0e3b5d7f9a2c
PENPOT_PUBLIC_URI=https://design.example.com
PENPOT_DATABASE_PASSWORD=P9!kL3$mN7xQ2wR8vT
PENPOT_DATABASE_URI=postgresql://db.internal:5432/penpot?sslmode=verify-full
PENPOT_REDIS_URI=rediss://:R6$pL2!mN8xK4qV9@redis.internal:6379/0
PENPOT_FLAGS=disable-registration enable-login-with-password
PENPOT_TELEMETRY_ENABLED=false
""")
    assert audit_env(good) == [], audit_env(good)
    print("PASS: Penpot .env auditor self-test passed (insecure=8 rules, hardened=0, sslmode=allow blocked).")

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
