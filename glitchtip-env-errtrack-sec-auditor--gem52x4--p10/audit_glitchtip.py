#!/usr/bin/env python3
"""GlitchTip self-hosted error tracking .env security auditor (CLI + JSON + --self-test)."""
import argparse, json, re
from urllib.parse import urlparse, parse_qs, unquote

WEAK = {"", "secret", "changeme", "glitchtip", "password", "admin", "dev", "test", "123456"}

def parse_env(text):
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = re.sub(r"^export\s+", "", k.strip())
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        else:
            v = re.sub(r"\s+#.*$", "", v).strip()
        env[k] = v
    return env

def weak_secret(v, n=32):
    s = v.strip()
    return s.lower() in WEAK or len(s) < n or len(set(s)) < 8

def audit_env(env):
    findings = []
    def add(rid, sev, key, msg):
        findings.append({"id": rid, "severity": sev, "key": key, "message": msg})

    # GLTP-001: SECRET_KEY
    if weak_secret(env.get("SECRET_KEY", ""), 32):
        add("GLTP-001", "CRITICAL", "SECRET_KEY", "Django SECRET_KEY missing or < 32 chars")

    # GLTP-002: DEBUG
    if env.get("DEBUG", "").strip().lower() in ("true", "1", "yes", "on"):
        add("GLTP-002", "CRITICAL", "DEBUG", "DEBUG=true enabled in production")

    # GLTP-003: DATABASE_URL sslmode & password
    dbu = env.get("DATABASE_URL", "").strip()
    pu = urlparse(dbu)
    sm = (parse_qs(pu.query).get("sslmode", [""])[-1]).lower()
    if not dbu or sm not in ("require", "verify-ca", "verify-full") or weak_secret(unquote(pu.password or ""), 12):
        add("GLTP-003", "HIGH", "DATABASE_URL", "DATABASE_URL missing strong password or sslmode=require|verify-ca|verify-full")

    # GLTP-004: GLITCHTIP_DOMAIN HTTPS
    dom = env.get("GLITCHTIP_DOMAIN", "").strip()
    pd = urlparse(dom)
    if pd.scheme.lower() != "https" or not pd.hostname or pd.username or pd.password:
        add("GLTP-004", "HIGH", "GLITCHTIP_DOMAIN", f"GLITCHTIP_DOMAIN='{dom or 'unset'}' must use https://")

    # GLTP-005: ALLOWED_HOSTS wildcard
    hosts = env.get("ALLOWED_HOSTS", "").strip()
    if not hosts or any("*" in h.strip() or h.strip().startswith(".") for h in hosts.split(",") if h.strip()):
        add("GLTP-005", "HIGH", "ALLOWED_HOSTS", "ALLOWED_HOSTS missing or contains wildcard '*'")

    # GLTP-006: ENABLE_USER_REGISTRATION
    if env.get("ENABLE_USER_REGISTRATION", "true").strip().lower() not in ("false", "0", "no", "off"):
        add("GLTP-006", "HIGH", "ENABLE_USER_REGISTRATION", "Open user registration is enabled")

    # GLTP-007: ENABLE_ORGANIZATION_CREATION
    if env.get("ENABLE_ORGANIZATION_CREATION", "true").strip().lower() not in ("false", "0", "no", "off"):
        add("GLTP-007", "MEDIUM", "ENABLE_ORGANIZATION_CREATION", "Unrestricted organization creation is enabled")

    # GLTP-008: REDIS_URL authentication & TLS
    rurl = env.get("REDIS_URL", "").strip()
    pr = urlparse(rurl)
    if not rurl or pr.scheme.lower() != "rediss" or weak_secret(unquote(pr.password or ""), 12):
        add("GLTP-008", "HIGH", "REDIS_URL", "REDIS_URL should use rediss:// with authentication password")

    # GLTP-009: EMAIL_URL TLS
    eurl = env.get("EMAIL_URL", "").strip()
    if eurl and not (eurl.lower().startswith("smtp+tls://") or eurl.lower().startswith("smtp+ssl://")):
        add("GLTP-009", "MEDIUM", "EMAIL_URL", "EMAIL_URL should use smtp+tls:// or smtp+ssl://")

    return findings

def self_test():
    insecure = parse_env("""
SECRET_KEY=glitchtip
DEBUG=true
DATABASE_URL=postgres://gt:pass@db:5432/gt?sslmode=disable
GLITCHTIP_DOMAIN=http://errors.example.com
ALLOWED_HOSTS=*
ENABLE_USER_REGISTRATION=true
ENABLE_ORGANIZATION_CREATION=true
REDIS_URL=redis://redis:6379/0
EMAIL_URL=smtp://user:pass@smtp.example.com:25
""")
    hardened = parse_env("""
SECRET_KEY=c1d2e3f4a5b60718293a4b5c6d7e8f90c1d2e3f4a5b60718293a4b5c6d7e8f90
DEBUG=false
DATABASE_URL=postgres://gt:GtDb%239xQ4!mW7@db.internal:5432/gt?sslmode=verify-full
GLITCHTIP_DOMAIN=https://errors.example.com
ALLOWED_HOSTS=errors.example.com
ENABLE_USER_REGISTRATION=false
ENABLE_ORGANIZATION_CREATION=false
REDIS_URL=rediss://:RdPass%239xQ4!mW7@redis.internal:6380/0
EMAIL_URL=smtp+tls://user:pass@smtp.example.com:587
""")
    fi, fh = audit_env(insecure), audit_env(hardened)
    assert len(fi) == 9, f"Expected 9 insecure findings, got {len(fi)}: {fi}"
    assert len(fh) == 0, f"Expected 0 hardened findings, got {len(fh)}: {fh}"
    print(f"GLITCHTIP_SELF_TEST PASS: insecure={len(fi)} hardened={len(fh)}")

def main():
    ap = argparse.ArgumentParser(description="GlitchTip .env security auditor")
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.env_file:
        ap.error("Provide an .env file or --self-test")
    with open(args.env_file, "r", encoding="utf-8") as f:
        res = audit_env(parse_env(f.read()))
    if args.json:
        print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    else:
        for item in res:
            print(f"[{item['severity']}] {item['id']} ({item['key']}): {item['message']}")
        print(f"Total findings: {len(res)}")

if __name__ == "__main__":
    main()
