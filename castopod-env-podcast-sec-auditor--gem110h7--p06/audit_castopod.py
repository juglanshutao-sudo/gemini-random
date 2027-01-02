#!/usr/bin/env python3
"""Castopod Self-Hosted Podcast/ActivityPub .env Security Auditor (gem110h7--p06)."""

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


def audit_castopod_env(text: str) -> list:
    env = parse_dotenv(text)
    findings = []

    def add(rule_id, severity, key, msg, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "key": key,
            "message": msg, "remediation": remediation,
        })

    # CP-001: CP_ANALYTICS_SALT strength (hashes listener IPs for OP3/GDPR privacy)
    salt = env.get("CP_ANALYTICS_SALT", "")
    if not salt:
        add("CP-001", "CRITICAL", "CP_ANALYTICS_SALT",
            "Missing CP_ANALYTICS_SALT: listener IP anonymization hashes are predictable.",
            "Set a cryptographically random >=32-char CP_ANALYTICS_SALT.")
    elif is_weak_secret(salt, min_len=32):
        add("CP-001", "CRITICAL", "CP_ANALYTICS_SALT",
            f"Weak CP_ANALYTICS_SALT (len={len(salt)}, entropy={shannon_entropy(salt):.2f}).",
            "Generate a strong random salt (>=32 chars).")

    # CP-002: CP_BASEURL HTTPS (required for ActivityPub federation & secure cookies)
    base_url = env.get("CP_BASEURL", "")
    if base_url:
        u = safe_urlparse(base_url)
        if not u or u.scheme != "https":
            if not (u and u.scheme == "http" and is_loopback(u.hostname or "")):
                add("CP-002", "HIGH", "CP_BASEURL",
                    f"CP_BASEURL '{base_url}' does not enforce HTTPS.",
                    "Set CP_BASEURL=https://<your-domain> for ActivityPub HTTP Signatures and TLS cookies.")

    # CP-003: CI_ENVIRONMENT debug/development mode in production
    ci_env = (env.get("CI_ENVIRONMENT") or "").strip().lower()
    if ci_env in ("development", "testing", "dev"):
        add("CP-003", "HIGH", "CI_ENVIRONMENT",
            f"CI_ENVIRONMENT={ci_env} exposes CodeIgniter debug toolbar and stack traces.",
            "Set CI_ENVIRONMENT=production on live servers.")

    # CP-004 / CP-005: Database credentials & root user
    db_pass = env.get("CP_DATABASE_PASSWORD", "")
    if db_pass and is_weak_secret(db_pass, min_len=12):
        add("CP-004", "HIGH", "CP_DATABASE_PASSWORD",
            "CP_DATABASE_PASSWORD is weak or default.",
            "Use a unique high-entropy MariaDB/MySQL password (>=16 chars).")
    db_user = (env.get("CP_DATABASE_USERNAME") or "").strip().lower()
    if db_user == "root":
        add("CP-005", "HIGH", "CP_DATABASE_USERNAME",
            "Castopod connects to MariaDB/MySQL as 'root'.",
            "Create a dedicated least-privilege database user for Castopod.")

    # CP-006: Redis cache password & remote host
    redis_host = env.get("CP_REDIS_HOST", "")
    redis_pass = env.get("CP_REDIS_PASSWORD", "")
    if redis_host and not is_loopback(redis_host) and not redis_pass:
        add("CP-006", "HIGH", "CP_REDIS_PASSWORD",
            f"Remote Redis host '{redis_host}' configured without CP_REDIS_PASSWORD.",
            "Require Redis AUTH and set a strong CP_REDIS_PASSWORD.")

    # CP-007: CodeIgniter encryption key (strip hex2bin: prefix and require 64 hex chars = 32 decoded bytes)
    enc_key = env.get("encryption.key", env.get("CP_ENCRYPTION_KEY", ""))
    if enc_key:
        if enc_key.startswith("hex2bin:"):
            raw_hex = enc_key[len("hex2bin:"):].strip()
            if not re.fullmatch(r"[0-9a-fA-F]{64,}", raw_hex) or shannon_entropy(raw_hex) < 3.0:
                add("CP-007", "HIGH", "encryption.key",
                    f"hex2bin encryption key must decode to >=32 random bytes (>=64 hex chars); got {len(raw_hex)} hex chars.",
                    "Generate a 32-byte key with `openssl rand -hex 32` and prefix with `hex2bin:`.")
        elif is_weak_secret(enc_key, min_len=32):
            add("CP-007", "HIGH", "encryption.key",
                "CodeIgniter encryption key is weak or short.",
                "Set a 32-byte hex2bin (64 hex chars) or base64 random encryption key.")

    # CP-008: Media S3 endpoint TLS & validity
    s3_ep = env.get("CP_S3_ENDPOINT", "")
    if s3_ep:
        u = safe_urlparse(s3_ep)
        if not u or not u.scheme or not u.hostname:
            add("CP-008", "HIGH", "CP_S3_ENDPOINT",
                f"CP_S3_ENDPOINT '{s3_ep}' is malformed.",
                "Use a valid https://<endpoint> URL for S3-compatible media storage.")
        elif u.scheme == "http" and not is_loopback(u.hostname):
            add("CP-008", "HIGH", "CP_S3_ENDPOINT",
                f"CP_S3_ENDPOINT '{s3_ep}' uses cleartext HTTP.",
                "Use https:// for remote S3-compatible media storage.")

    # CP-009: Email SMTP TLS
    smtp_host = env.get("CP_EMAIL_SMTPHOST", "")
    smtp_crypto = (env.get("CP_EMAIL_SMTPCRYPTO") or "").strip().lower()
    if smtp_host and not is_loopback(smtp_host) and smtp_crypto not in ("tls", "ssl"):
        add("CP-009", "MEDIUM", "CP_EMAIL_SMTPCRYPTO",
            f"Remote SMTP host '{smtp_host}' does not enforce tls/ssl (got '{smtp_crypto}').",
            "Set CP_EMAIL_SMTPCRYPTO=tls or ssl.")

    return findings

def run_self_test():
    insecure = """
CP_ANALYTICS_SALT=changeme
CP_BASEURL=http://podcast.example.org
CI_ENVIRONMENT=development
CP_DATABASE_USERNAME=root
CP_DATABASE_PASSWORD=castopod
CP_REDIS_HOST=redis.internal
CP_ENCRYPTION_KEY="hex2bin:9a4f8c2e1b7d6034a5e9f2c8d1b4a7e0" # only 16 bytes (32 hex chars)
CP_S3_ENDPOINT=http://minio.internal:9000
CP_EMAIL_SMTPHOST=mail.example.org
CP_EMAIL_SMTPCRYPTO=none
"""
    f_bad = audit_castopod_env(insecure)
    ids_bad = {f["rule_id"] for f in f_bad}
    for req in ("CP-001", "CP-002", "CP-003", "CP-004", "CP-005", "CP-006", "CP-007", "CP-008", "CP-009"):
        assert req in ids_bad, f"Missing expected rule {req} in {ids_bad}"

    secure = """
CP_ANALYTICS_SALT="7nB4vC9xZ2mK5jH8gF1dS6aP3oI0uY4t" # production salt
CP_BASEURL="https://podcast.example.org"
CI_ENVIRONMENT="production"
CP_DATABASE_USERNAME="castopod_app"
CP_DATABASE_PASSWORD="K9#vB2$nM7@qW4xR1!"
CP_REDIS_HOST="redis.internal"
CP_REDIS_PASSWORD="R8$pL3#mN9@kJ2vC6!"
CP_ENCRYPTION_KEY="hex2bin:9a4f8c2e1b7d6034a5e9f2c8d1b4a7e03c6b9f12d4e8a075c3b1e9d6f2a4c801"
CP_S3_ENDPOINT="https://s3.eu-west-1.amazonaws.com"
CP_EMAIL_SMTPHOST="mail.example.org"
CP_EMAIL_SMTPCRYPTO="tls"
"""
    f_ok = audit_castopod_env(secure)
    assert len(f_ok) == 0, f"Expected 0 findings on secure config, got {f_ok}"
    print(f"SELF-TEST PASS: insecure={len(f_bad)} findings ({sorted(ids_bad)}), secure=0 findings")

def main():
    ap = argparse.ArgumentParser(description="Audit Castopod self-hosted .env security configuration.")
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
        findings = audit_castopod_env(fh.read())
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)

if __name__ == "__main__":
    main()
