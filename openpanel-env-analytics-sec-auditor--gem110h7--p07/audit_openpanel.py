#!/usr/bin/env python3
"""OpenPanel Self-Hosted Product Analytics .env Security Auditor (gem110h7--p07)."""

import argparse, json, math, re, sys
from urllib.parse import urlparse

def _strip_quoted_or_comment(val: str) -> str:
    val = val.strip()
    if not val:
        return ""
    if val[0] in ('"', "'"):
        q = val[0]
        out = []
        i = 1
        while i < len(val):
            ch = val[i]
            if q == '"' and ch == "\\" and i + 1 < len(val):
                out.append(val[i + 1])
                i += 2
                continue
            if ch == q:
                return "".join(out)
            out.append(ch)
            i += 1
        return "".join(out)
    return re.sub(r"\s+#.*$", "", val).strip()

def parse_dotenv(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        if not key:
            continue
        env[key] = _strip_quoted_or_comment(val)
    return env

def safe_urlparse(url: str):
    try:
        return urlparse(url)
    except ValueError:
        return None

def is_loopback(host: str) -> bool:
    if not host:
        return False
    h = host.strip().lower().strip("[]")
    return h in ("localhost", "127.0.0.1", "::1")

def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())

def is_weak_secret(val: str, min_len: int = 32) -> bool:
    v = (val or "").strip()
    if len(v) < min_len:
        return True
    low = v.lower()
    for bad in ("changeme", "secret", "password", "example", "replace", "123456", "default", "test", "dummy", "your_"):
        if bad in low:
            return True
    return shannon_entropy(v) < 3.0

def truthy(val: str) -> bool:
    return (val or "").strip().lower() in ("1", "true", "yes", "on")


def audit_openpanel_env(text: str) -> list:
    env = parse_dotenv(text)
    findings = []

    def add(rule_id, severity, key, msg, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "key": key,
            "message": msg, "remediation": remediation,
        })

    # OP-001: COOKIE_SECRET strength
    cookie_sec = env.get("COOKIE_SECRET", "")
    if not cookie_sec:
        add("OP-001", "CRITICAL", "COOKIE_SECRET",
            "Missing COOKIE_SECRET: session cookies cannot be securely signed/encrypted.",
            "Generate a random >=32-char COOKIE_SECRET (`openssl rand -hex 32`).")
    elif is_weak_secret(cookie_sec, min_len=32):
        add("OP-001", "CRITICAL", "COOKIE_SECRET",
            f"Weak COOKIE_SECRET (len={len(cookie_sec)}, entropy={shannon_entropy(cookie_sec):.2f}).",
            "Replace with a 32+ char high-entropy random secret.")

    # OP-002 / OP-003: DATABASE_URL (PostgreSQL) TLS & password
    db_url = env.get("DATABASE_URL", "")
    if db_url:
        u = safe_urlparse(db_url)
        if not u or not u.scheme or not u.hostname:
            add("OP-002", "HIGH", "DATABASE_URL", f"Malformed DATABASE_URL '{db_url}'.", "Provide a valid postgresql:// URI.")
        else:
            if not is_loopback(u.hostname):
                q = (u.query or "").lower()
                if "sslmode=disable" in q or "sslmode=allow" in q:
                    add("OP-002", "HIGH", "DATABASE_URL",
                        f"Remote PostgreSQL host '{u.hostname}' disables TLS.",
                        "Use sslmode=require or sslmode=verify-full.")
                elif "sslmode=require" not in q and "sslmode=verify-ca" not in q and "sslmode=verify-full" not in q:
                    add("OP-002", "MEDIUM", "DATABASE_URL",
                        f"Remote PostgreSQL host '{u.hostname}' omits explicit strict sslmode.",
                        "Add ?sslmode=require to DATABASE_URL.")
            if u.password and is_weak_secret(u.password, min_len=12):
                add("OP-003", "HIGH", "DATABASE_URL",
                    "PostgreSQL password in DATABASE_URL is weak.",
                    "Rotate to a >=16-char high-entropy password.")

    # OP-004 / OP-005: CLICKHOUSE_URL TLS & credentials
    ch_url = env.get("CLICKHOUSE_URL", "")
    if ch_url:
        u = safe_urlparse(ch_url)
        if not u or not u.scheme or not u.hostname:
            add("OP-004", "HIGH", "CLICKHOUSE_URL", f"Malformed CLICKHOUSE_URL '{ch_url}'.", "Provide a valid https:// ClickHouse URI.")
        else:
            if not is_loopback(u.hostname):
                if u.scheme == "http":
                    add("OP-004", "HIGH", "CLICKHOUSE_URL",
                        f"Remote ClickHouse host '{u.hostname}' uses cleartext HTTP.",
                        "Use https:// (port 8443) for remote ClickHouse analytics transport.")
                if not u.password:
                    add("OP-005", "HIGH", "CLICKHOUSE_URL",
                        f"Remote ClickHouse host '{u.hostname}' has no password in URI.",
                        "Configure ClickHouse authentication and non-empty credentials.")
            if u.password and is_weak_secret(u.password, min_len=12):
                add("OP-005", "HIGH", "CLICKHOUSE_URL",
                    "ClickHouse password in CLICKHOUSE_URL is weak or default.",
                    "Use a >=16-char high-entropy password for ClickHouse.")

    # OP-006 / OP-007: REDIS_URL TLS & auth on remote host
    redis_url = env.get("REDIS_URL", "")
    if redis_url:
        u = safe_urlparse(redis_url)
        if not u or not u.scheme or not u.hostname:
            add("OP-006", "HIGH", "REDIS_URL", f"Malformed REDIS_URL '{redis_url}'.", "Provide a valid rediss:// URI.")
        else:
            if not is_loopback(u.hostname):
                if u.scheme == "redis":
                    add("OP-006", "MEDIUM", "REDIS_URL",
                        f"Remote Redis '{u.hostname}' uses unencrypted redis:// scheme.",
                        "Use rediss:// with TLS when Redis crosses host boundaries.")
                if not u.password:
                    add("OP-007", "HIGH", "REDIS_URL",
                        f"Remote Redis '{u.hostname}' has no AUTH password.",
                        "Set Redis requirepass and embed credentials in rediss://.")
            if u.password and is_weak_secret(u.password, min_len=12):
                add("OP-007", "HIGH", "REDIS_URL",
                    "Redis password in REDIS_URL is weak or default.",
                    "Rotate Redis AUTH password to >=16 high-entropy chars.")

    # OP-008: NEXT_PUBLIC_API_URL / NEXT_PUBLIC_DASHBOARD_URL HTTPS
    for k in ("NEXT_PUBLIC_API_URL", "NEXT_PUBLIC_DASHBOARD_URL"):
        v = env.get(k, "")
        if v:
            u = safe_urlparse(v)
            if not u or not u.scheme or not u.hostname:
                add("OP-008", "HIGH", k, f"{k} is malformed ('{v}').", "Set a valid https://<domain> URL.")
            elif u.scheme == "http" and not is_loopback(u.hostname):
                add("OP-008", "HIGH", k,
                    f"{k} uses cleartext HTTP on non-loopback host '{u.hostname}'.",
                    "Enforce https:// for OpenPanel API and Dashboard public URLs.")

    # OP-009: ALLOW_REGISTRATION open public signup
    if truthy(env.get("ALLOW_REGISTRATION", "")):
        add("OP-009", "MEDIUM", "ALLOW_REGISTRATION",
            "ALLOW_REGISTRATION=true allows arbitrary users to create accounts.",
            "Set ALLOW_REGISTRATION=false after provisioning admin accounts.")

    return findings

def run_self_test():
    insecure = """
COOKIE_SECRET="secret123" # comment
DATABASE_URL=postgresql://op:weakpass@pg.internal:5432/openpanel?sslmode=disable
CLICKHOUSE_URL=http://op:123456@ch.internal:8123
REDIS_URL=redis://:changeme@redis.internal:6379
NEXT_PUBLIC_API_URL=http://api.analytics.example.com
NEXT_PUBLIC_DASHBOARD_URL=not_a_url
ALLOW_REGISTRATION=true
"""
    f_bad = audit_openpanel_env(insecure)
    ids_bad = {f["rule_id"] for f in f_bad}
    for req in ("OP-001", "OP-002", "OP-003", "OP-004", "OP-005", "OP-006", "OP-007", "OP-008", "OP-009"):
        assert req in ids_bad, f"Missing expected rule {req} in {ids_bad}"

    secure = """
COOKIE_SECRET="4mN8pQ2rT6vW0xY3zA5bC7dE9fG1hJ4k" # prod cookie key
DATABASE_URL="postgresql://op:P9mK2vN7qR4xL1zW8c@pg.internal:5432/openpanel?sslmode=require"
CLICKHOUSE_URL="https://op:Ch8kL3mP9vR2xW6nT4@ch.internal:8443"
REDIS_URL="rediss://:Rd7nM2pQ8vK4xT9bL3@redis.internal:6379"
NEXT_PUBLIC_API_URL="https://api.analytics.example.com"
NEXT_PUBLIC_DASHBOARD_URL="https://app.analytics.example.com"
ALLOW_REGISTRATION="false"
"""
    f_ok = audit_openpanel_env(secure)
    assert len(f_ok) == 0, f"Expected 0 findings on secure config, got {f_ok}"
    print(f"SELF-TEST PASS: insecure={len(f_bad)} findings ({sorted(ids_bad)}), secure=0 findings")

def main():
    ap = argparse.ArgumentParser(description="Audit OpenPanel self-hosted .env security configuration.")
    ap.add_argument("env_file", nargs="?", help="Path to .env file")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-test")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.env_file:
        ap.error("Provide env_file or --self-test")
    with open(args.env_file, "r", encoding="utf-8") as fh:
        findings = audit_openpanel_env(fh.read())
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)

if __name__ == "__main__":
    main()
