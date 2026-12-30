#!/usr/bin/env python3
"""Langfuse LLM observability platform .env production security configuration auditor."""

import argparse
import ipaddress
import json
import re
from urllib.parse import urlparse, unquote

WEAK_SECRETS = {
    "", "changeme", "change-me", "secret", "password", "admin", "root",
    "test", "dev", "default", "123456", "12345678", "strapi", "dify",
    "langfuse", "forgejo", "mysecret", "tobemodified", "replace_me",
    "your-secret-here", "example", "dify-sandbox", "difyai123456",
    "sk-9f73s3ljtxvcmt3blb3ljtqtskighxvcmt3blbkfjlk7u"
}

def parse_env_text(text: str) -> dict:
    """State-machine .env parser supporting export, quotes, escapes, and inline # comments."""
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export[\t ]+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip()
        if not key:
            continue
        v = v.strip()
        if not v:
            env[key] = ""
            continue
        if v[0] in ("'", '"'):
            quote = v[0]
            out = []
            i = 1
            while i < len(v):
                ch = v[i]
                if quote == '"' and ch == "\\" and i + 1 < len(v):
                    out.append(v[i + 1])
                    i += 2
                    continue
                if ch == quote:
                    break
                out.append(ch)
                i += 1
            env[key] = "".join(out).strip()
        else:
            m = re.search(r"[\t ]+#", v)
            if m:
                v = v[:m.start()]
            env[key] = v.strip()
    return env

def is_loopback_host(host: str) -> bool:
    if not host:
        return False
    h = host.strip().lower().strip("[]")
    if h in ("localhost", "127.0.0.1", "::1"):
        return True
    try:
        ip = ipaddress.ip_address(h)
        if ip.is_loopback:
            return True
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped and ip.ipv4_mapped.is_loopback:
            return True
    except ValueError:
        pass
    return False

def is_weak_secret(val: str, min_len: int = 16) -> bool:
    v = (val or "").strip()
    if len(v) < min_len:
        return True
    if v.lower() in WEAK_SECRETS:
        return True
    if len(set(v)) < 6:
        return True
    return False


def audit_env(env: dict) -> list:
    findings = []
    if is_weak_secret(env.get("NEXTAUTH_SECRET", ""), 32):
        findings.append({"id": "LF-001", "severity": "CRITICAL", "key": "NEXTAUTH_SECRET",
                         "msg": "NEXTAUTH_SECRET must be a strong random secret (>=32 chars)."})
    if is_weak_secret(env.get("SALT", ""), 24) or env.get("SALT", "").strip() == env.get("NEXTAUTH_SECRET", "").strip():
        findings.append({"id": "LF-002", "severity": "CRITICAL", "key": "SALT",
                         "msg": "SALT must be a strong random string (>=24 chars) for API key hashing."})
    ek = env.get("ENCRYPTION_KEY", "").strip()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", ek) or len(set(ek.lower())) < 6:
        findings.append({"id": "LF-003", "severity": "CRITICAL", "key": "ENCRYPTION_KEY",
                         "msg": "ENCRYPTION_KEY must be a non-trivial 64-character hex (256-bit) key."})
    nurl = env.get("NEXTAUTH_URL", "").strip()
    if nurl:
        u = urlparse(nurl)
        if u.scheme == "http" and not is_loopback_host(u.hostname or ""):
            findings.append({"id": "LF-004", "severity": "HIGH", "key": "NEXTAUTH_URL",
                             "msg": "NEXTAUTH_URL uses plaintext http:// on a non-loopback host."})
    durl = env.get("DATABASE_URL", "").strip()
    if not durl:
        findings.append({"id": "LF-005", "severity": "HIGH", "key": "DATABASE_URL", "msg": "DATABASE_URL is missing."})
    else:
        try:
            u = urlparse(durl)
            pw = unquote(u.password or "")
            remote = bool(u.hostname) and not is_loopback_host(u.hostname)
            q = (u.query or "").lower()
            strong_ssl = any(m in q for m in ("sslmode=require", "sslmode=verify-ca", "sslmode=verify-full"))
            bad_db = is_weak_secret(pw, 12) or (remote and not strong_ssl)
        except ValueError:
            bad_db = True
        if bad_db:
            findings.append({"id": "LF-005", "severity": "HIGH", "key": "DATABASE_URL",
                             "msg": "DATABASE_URL has a weak password or disables SSL on a remote database."})
    if env.get("AUTH_DISABLE_SIGNUP", "").strip().lower() not in ("true", "1", "yes"):
        findings.append({"id": "LF-006", "severity": "MEDIUM", "key": "AUTH_DISABLE_SIGNUP",
                         "msg": "AUTH_DISABLE_SIGNUP is not enabled; anyone can self-register accounts."})
    if is_weak_secret(env.get("CLICKHOUSE_PASSWORD", ""), 12) or is_weak_secret(env.get("REDIS_AUTH", ""), 12):
        findings.append({"id": "LF-007", "severity": "HIGH", "key": "CLICKHOUSE_PASSWORD/REDIS_AUTH",
                         "msg": "CLICKHOUSE_PASSWORD or REDIS_AUTH is weak or missing (<12 chars)."})
    return findings

def self_test():
    vuln = """
    NEXTAUTH_SECRET=mysecret
    SALT=changeme
    ENCRYPTION_KEY=0000000000000000000000000000000000000000000000000000000000000000
    NEXTAUTH_URL=http://langfuse.example.com
    DATABASE_URL=postgresql://postgres:postgres@db.example.com:5432/langfuse?sslmode=disable
    AUTH_DISABLE_SIGNUP=false
    CLICKHOUSE_PASSWORD=clickhouse
    REDIS_AUTH=myredissecret
    """
    hardened = """
    NEXTAUTH_SECRET="N9#kP4!mX7qR2wL8vC5bT1yH6jD3sF0g"
    SALT="S8$vL3@nM6qK9wP2xR5cT1jH"
    ENCRYPTION_KEY="a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90"
    NEXTAUTH_URL=https://langfuse.example.com
    DATABASE_URL=postgresql://lf_user:P9%23xM4%21vK7qW2nR@db.example.com:5432/langfuse?sslmode=require
    AUTH_DISABLE_SIGNUP=true
    CLICKHOUSE_PASSWORD="C7#rT3!mK9pW2xL6nV"
    REDIS_AUTH="R6$hJ2@nP8qM4wK9vX"
    """
    f_vuln = audit_env(parse_env_text(vuln))
    f_hard = audit_env(parse_env_text(hardened))
    print(f"Langfuse self-test: vuln={len(f_vuln)} findings, hardened={len(f_hard)} findings")
    assert len(f_vuln) == 7 and len(f_hard) == 0, (f_vuln, f_hard)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.env_file:
        ap.error("Provide an env_file or --self-test")
    with open(args.env_file, encoding="utf-8") as fh:
        print(json.dumps(audit_env(parse_env_text(fh.read())), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
