#!/usr/bin/env python3
"""Typebot Self-Hosted .env Security Configuration Auditor (gem110h7--p05)."""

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


def audit_typebot_env(text: str) -> list:
    env = parse_dotenv(text)
    findings = []

    def add(rule_id, severity, key, msg, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "key": key,
            "message": msg, "remediation": remediation,
        })

    # TB-001: ENCRYPTION_SECRET strength (Typebot requires 32-char AES-256 key)
    enc = env.get("ENCRYPTION_SECRET", "")
    if not enc:
        add("TB-001", "CRITICAL", "ENCRYPTION_SECRET",
            "Missing ENCRYPTION_SECRET: credentials and OAuth tokens in Typebot DB cannot be safely encrypted.",
            "Generate a 32-byte random secret (`openssl rand -base64 24 | tr -d '\n'`).")
    elif is_weak_secret(enc, min_len=32):
        add("TB-001", "CRITICAL", "ENCRYPTION_SECRET",
            f"Weak or short ENCRYPTION_SECRET (len={len(enc)}, entropy={shannon_entropy(enc):.2f}).",
            "Replace with a cryptographically random >=32-char secret.")

    # TB-002: DATABASE_URL TLS & weak credentials
    db_url = env.get("DATABASE_URL", "")
    if db_url:
        u = safe_urlparse(db_url)
        if not u or not u.scheme or not u.hostname:
            add("TB-002", "HIGH", "DATABASE_URL", "Malformed DATABASE_URL.", "Use a valid postgresql:// URI.")
        else:
            host = u.hostname or ""
            q = (u.query or "").lower()
            if not is_loopback(host):
                if "sslmode=disable" in q or "sslmode=allow" in q:
                    add("TB-002", "HIGH", "DATABASE_URL",
                        f"Remote PostgreSQL host '{host}' disables TLS ({u.query}).",
                        "Set sslmode=require or sslmode=verify-full for non-loopback DB hosts.")
                elif "sslmode=require" not in q and "sslmode=verify-ca" not in q and "sslmode=verify-full" not in q:
                    add("TB-002", "MEDIUM", "DATABASE_URL",
                        f"Remote PostgreSQL host '{host}' omits explicit strict sslmode.",
                        "Append ?sslmode=require (or verify-full) to DATABASE_URL.")
            if u.password and is_weak_secret(u.password, min_len=12):
                add("TB-003", "HIGH", "DATABASE_URL",
                    "PostgreSQL password in DATABASE_URL is weak or default.",
                    "Use a unique high-entropy password (>=16 chars).")

    # TB-004: NEXTAUTH_URL & NEXT_PUBLIC_VIEWER_URL HTTPS enforcement
    for url_key in ("NEXTAUTH_URL", "NEXT_PUBLIC_VIEWER_URL"):
        val = env.get(url_key, "")
        if val:
            u = safe_urlparse(val)
            if not u or not u.scheme or not u.hostname:
                add("TB-004", "HIGH", url_key,
                    f"{url_key} is malformed ('{val}').",
                    "Set a valid https://<domain> URL.")
            elif u.scheme == "http" and not is_loopback(u.hostname):
                add("TB-004", "HIGH", url_key,
                    f"{url_key} uses cleartext HTTP on non-loopback host '{u.hostname}'.",
                    "Serve Typebot over HTTPS behind TLS termination and set https://.")

    # TB-005: Open signup / DISABLE_SIGNUP
    if not truthy(env.get("DISABLE_SIGNUP", "")):
        add("TB-005", "HIGH", "DISABLE_SIGNUP",
            "DISABLE_SIGNUP is not enabled; anyone on the network can register workspaces.",
            "Set DISABLE_SIGNUP=true for private/internal deployments and configure ADMIN_EMAIL.")

    # TB-006: S3_ACCESS_KEY / S3_SECRET_KEY / S3_ENDPOINT TLS
    s3_ep = env.get("S3_ENDPOINT", "")
    s3_ssl = env.get("S3_SSL", "")
    if s3_ep and s3_ssl and not truthy(s3_ssl):
        u_s3 = safe_urlparse(s3_ep if "://" in s3_ep else f"//{s3_ep}")
        s3_host = u_s3.hostname if u_s3 else ""
        if not s3_host or not is_loopback(s3_host):
            add("TB-006", "HIGH", "S3_SSL",
                f"S3_SSL is disabled for non-loopback endpoint '{s3_ep}'.",
                "Set S3_SSL=true to protect uploaded chatbot files and credentials in transit.")
    s3_sec = env.get("S3_SECRET_KEY", "")
    if s3_sec and is_weak_secret(s3_sec, min_len=16):
        add("TB-007", "HIGH", "S3_SECRET_KEY",
            "S3_SECRET_KEY appears weak or placeholder.",
            "Rotate S3 credentials with >=24-char random keys.")

    # TB-008: SMTP_SECURE disabled on remote host
    smtp_host = env.get("SMTP_HOST", "")
    if smtp_host and not is_loopback(smtp_host) and env.get("SMTP_SECURE") is not None:
        if not truthy(env.get("SMTP_SECURE", "")):
            add("TB-008", "MEDIUM", "SMTP_SECURE",
                f"SMTP_SECURE is false for remote mail host '{smtp_host}'.",
                "Enable SMTP_SECURE=true (SMTPS/TLS) for remote SMTP relays.")

    # TB-009: DEBUG logging
    if truthy(env.get("DEBUG", "")):
        add("TB-009", "LOW", "DEBUG",
            "DEBUG logging is enabled in .env.",
            "Unset DEBUG or set DEBUG=false in production.")

    return findings

def run_self_test():
    insecure = """
export ENCRYPTION_SECRET="changeme-short" # inline comment
DATABASE_URL="postgresql://typebot:password123@db.internal:5432/typebot?sslmode=disable"
NEXTAUTH_URL=http://bot.example.com
NEXT_PUBLIC_VIEWER_URL=not-a-valid-url
DISABLE_SIGNUP=false
S3_ENDPOINT=http://minio.internal:9000
S3_SSL=false
S3_SECRET_KEY=minio123
SMTP_HOST=smtp.example.com
SMTP_SECURE=false
DEBUG=true
"""
    f_bad = audit_typebot_env(insecure)
    ids_bad = {f["rule_id"] for f in f_bad}
    for req in ("TB-001", "TB-002", "TB-003", "TB-004", "TB-005", "TB-006", "TB-007", "TB-008", "TB-009"):
        assert req in ids_bad, f"Missing expected rule {req} in {ids_bad}"

    secure = """
ENCRYPTION_SECRET="9fK2mP7qR4tW8xZ1cV5bN3jH6gD0sL2a" # production key
DATABASE_URL="postgresql://typebot:Xy9kL2mP7qR4vW8zN3@db.internal:5432/typebot?sslmode=verify-full"
NEXTAUTH_URL="https://bot.example.com"
NEXT_PUBLIC_VIEWER_URL="https://viewer.example.com"
DISABLE_SIGNUP="true"
S3_ENDPOINT="http://[::1]:9000"
S3_SSL="false"
S3_SECRET_KEY="8hJ3kL9pQ2wE5rT7yU1iO4aS6dF0gH2j"
SMTP_HOST="smtp.example.com"
SMTP_SECURE="true"
"""
    f_ok = audit_typebot_env(secure)
    assert len(f_ok) == 0, f"Expected 0 findings on secure config, got {f_ok}"
    print(f"SELF-TEST PASS: insecure={len(f_bad)} findings ({sorted(ids_bad)}), secure=0 findings")

def main():
    ap = argparse.ArgumentParser(description="Audit Typebot self-hosted .env security configuration.")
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
        findings = audit_typebot_env(fh.read())
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)

if __name__ == "__main__":
    main()
