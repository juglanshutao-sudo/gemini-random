#!/usr/bin/env python3
"""Vikunja self-hosted task manager .env security auditor (CLI + JSON + --self-test)."""
import argparse, json, re
from urllib.parse import urlparse

WEAK = {"", "secret", "changeme", "vikunja", "password", "admin", "dev", "test", "123456"}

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

    # VKJ-001: VIKUNJA_SERVICE_JWTSECRET
    if weak_secret(env.get("VIKUNJA_SERVICE_JWTSECRET", ""), 32):
        add("VKJ-001", "CRITICAL", "VIKUNJA_SERVICE_JWTSECRET", "JWT signing secret missing or < 32 chars")

    # VKJ-002: VIKUNJA_DATABASE_PASSWORD
    if weak_secret(env.get("VIKUNJA_DATABASE_PASSWORD", ""), 16):
        add("VKJ-002", "CRITICAL", "VIKUNJA_DATABASE_PASSWORD", "Database password missing or < 16 chars")

    # VKJ-003: VIKUNJA_DATABASE_SSLMODE
    sm = env.get("VIKUNJA_DATABASE_SSLMODE", "").strip().lower()
    if env.get("VIKUNJA_DATABASE_TYPE", "postgres").strip().lower() != "sqlite" and sm not in ("require", "verify-ca", "verify-full"):
        add("VKJ-003", "HIGH", "VIKUNJA_DATABASE_SSLMODE", f"VIKUNJA_DATABASE_SSLMODE='{sm or 'unset'}' must be require|verify-ca|verify-full")

    # VKJ-004: VIKUNJA_SERVICE_PUBLICURL HTTPS
    pub = env.get("VIKUNJA_SERVICE_PUBLICURL", "").strip()
    pp = urlparse(pub)
    if pp.scheme.lower() != "https" or not pp.hostname or pp.username or pp.password:
        add("VKJ-004", "HIGH", "VIKUNJA_SERVICE_PUBLICURL", f"Public URL '{pub or 'unset'}' must use https://")

    # VKJ-005: VIKUNJA_SERVICE_ENABLEREGISTRATION
    if env.get("VIKUNJA_SERVICE_ENABLEREGISTRATION", "true").strip().lower() not in ("false", "0", "no"):
        add("VKJ-005", "HIGH", "VIKUNJA_SERVICE_ENABLEREGISTRATION", "Open registration enabled by default; set false for private instances")

    # VKJ-006: VIKUNJA_CORS_ORIGINS wildcard
    cors = env.get("VIKUNJA_CORS_ORIGINS", "").strip()
    if "*" in [x.strip() for x in cors.split(",") if x.strip()]:
        add("VKJ-006", "HIGH", "VIKUNJA_CORS_ORIGINS", "Wildcard '*' in CORS origins exposes authenticated API responses")

    # VKJ-007: VIKUNJA_SERVICE_INTERFACE wildcard bind (IPv4 0.0.0.0 or IPv6 [::]: or :port)
    iface = env.get("VIKUNJA_SERVICE_INTERFACE", "").strip()
    if not iface or iface.startswith("0.0.0.0:") or iface.startswith("[::]:") or iface.startswith("::") or iface.startswith(":"):
        add("VKJ-007", "MEDIUM", "VIKUNJA_SERVICE_INTERFACE", f"Wildcard interface '{iface}' exposes service beyond reverse proxy")

    # VKJ-008: VIKUNJA_MAILER_FORCESSL
    if env.get("VIKUNJA_MAILER_ENABLED", "").strip().lower() in ("true", "1", "yes"):
        if env.get("VIKUNJA_MAILER_FORCESSL", "").strip().lower() not in ("true", "1", "yes"):
            add("VKJ-008", "MEDIUM", "VIKUNJA_MAILER_FORCESSL", "Mailer enabled without VIKUNJA_MAILER_FORCESSL=true")

    # VKJ-009: VIKUNJA_METRICS_ENABLED without auth secret
    if env.get("VIKUNJA_METRICS_ENABLED", "").strip().lower() in ("true", "1", "yes"):
        if weak_secret(env.get("VIKUNJA_METRICS_PASSWORD", ""), 16):
            add("VKJ-009", "MEDIUM", "VIKUNJA_METRICS_PASSWORD", "Prometheus metrics endpoint enabled without strong VIKUNJA_METRICS_PASSWORD")

    return findings

def self_test():
    insecure = parse_env("""
VIKUNJA_SERVICE_JWTSECRET=vikunja
VIKUNJA_DATABASE_PASSWORD=secret
VIKUNJA_DATABASE_SSLMODE=disable
VIKUNJA_SERVICE_PUBLICURL=http://tasks.example.com
VIKUNJA_SERVICE_ENABLEREGISTRATION=true
VIKUNJA_CORS_ORIGINS=*
VIKUNJA_SERVICE_INTERFACE=[::]:3456
VIKUNJA_MAILER_ENABLED=true
VIKUNJA_MAILER_FORCESSL=false
VIKUNJA_METRICS_ENABLED=true
VIKUNJA_METRICS_PASSWORD=
""")
    hardened = parse_env("""
VIKUNJA_SERVICE_JWTSECRET=f0e1d2c3b4a5968778695a4b3c2d1e0ff0e1d2c3b4a5968778695a4b3c2d1e0f
VIKUNJA_DATABASE_PASSWORD=Vk9#pL2$mR7@qT4!xW8^zN1&
VIKUNJA_DATABASE_SSLMODE=verify-full
VIKUNJA_SERVICE_PUBLICURL=https://tasks.example.com
VIKUNJA_SERVICE_ENABLEREGISTRATION=false
VIKUNJA_CORS_ORIGINS=https://tasks.example.com
VIKUNJA_SERVICE_INTERFACE=127.0.0.1:3456
VIKUNJA_MAILER_ENABLED=true
VIKUNJA_MAILER_FORCESSL=true
VIKUNJA_METRICS_ENABLED=true
VIKUNJA_METRICS_PASSWORD=Mt8#qR4$wL2@vB9!kP5^nZ3&
""")
    fi, fh = audit_env(insecure), audit_env(hardened)
    assert len(fi) == 9, f"Expected 9 insecure findings, got {len(fi)}: {fi}"
    assert len(fh) == 0, f"Expected 0 hardened findings, got {len(fh)}: {fh}"
    print(f"VIKUNJA_SELF_TEST PASS: insecure={len(fi)} hardened={len(fh)}")

def main():
    ap = argparse.ArgumentParser(description="Vikunja .env security auditor")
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
