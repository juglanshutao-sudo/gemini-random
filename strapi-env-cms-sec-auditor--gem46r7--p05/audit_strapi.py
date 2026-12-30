#!/usr/bin/env python3
"""Strapi Headless CMS .env production security configuration auditor."""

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
    app_keys = [k.strip() for k in env.get("APP_KEYS", "").split(",") if k.strip()]
    if len(app_keys) < 2 or len(set(app_keys)) < len(app_keys) or any(is_weak_secret(k, 16) for k in app_keys):
        findings.append({"id": "ST-001", "severity": "CRITICAL", "key": "APP_KEYS",
                         "msg": "APP_KEYS must contain at least 2 strong (>=16 char) comma-separated keys."})
    sec_keys = ["API_TOKEN_SALT", "ADMIN_JWT_SECRET", "TRANSFER_TOKEN_SALT", "JWT_SECRET"]
    vals = [env.get(k, "").strip() for k in sec_keys]
    if any(is_weak_secret(v, 16) for v in vals) or len(set(vals)) < len(sec_keys):
        findings.append({"id": "ST-002", "severity": "CRITICAL", "key": ",".join(sec_keys),
                         "msg": "API_TOKEN_SALT, ADMIN_JWT_SECRET, TRANSFER_TOKEN_SALT, and JWT_SECRET must all be unique strong secrets (>=16 chars)."})
    if env.get("NODE_ENV", "").strip().lower() != "production":
        findings.append({"id": "ST-003", "severity": "HIGH", "key": "NODE_ENV",
                         "msg": "NODE_ENV is not set to 'production', exposing debug/dev behaviors."})
    if env.get("DATABASE_CLIENT", "").strip().lower() == "sqlite":
        findings.append({"id": "ST-004", "severity": "MEDIUM", "key": "DATABASE_CLIENT",
                         "msg": "DATABASE_CLIENT=sqlite is unsuitable for concurrent production deployments."})
    db_host = env.get("DATABASE_HOST", "").strip()
    db_url = env.get("DATABASE_URL", "").strip()
    db_ssl = env.get("DATABASE_SSL", "").strip().lower()
    db_pass = env.get("DATABASE_PASSWORD", "").strip()
    if db_url:
        u = urlparse(db_url)
        pw = unquote(u.password or "")
        remote = bool(u.hostname) and not is_loopback_host(u.hostname)
        q = (u.query or "").lower()
        has_strong_ssl = any(m in q for m in ("sslmode=require", "sslmode=verify-ca", "sslmode=verify-full")) or db_ssl in ("true", "1", "yes")
        if (remote and not has_strong_ssl) or is_weak_secret(pw, 12):
            findings.append({"id": "ST-005", "severity": "HIGH", "key": "DATABASE_URL",
                             "msg": "DATABASE_URL disables SSL on a remote host or contains a weak password."})
    elif db_host and not is_loopback_host(db_host):
        if db_ssl not in ("true", "1", "yes") or is_weak_secret(db_pass, 12):
            findings.append({"id": "ST-005", "severity": "HIGH", "key": "DATABASE_SSL/DATABASE_PASSWORD",
                             "msg": "Remote database connection lacks DATABASE_SSL=true or uses a weak password."})
    pub_url = env.get("PUBLIC_URL", "").strip()
    if pub_url:
        u = urlparse(pub_url)
        if u.scheme == "http" and not is_loopback_host(u.hostname or ""):
            findings.append({"id": "ST-006", "severity": "HIGH", "key": "PUBLIC_URL",
                             "msg": "PUBLIC_URL uses plaintext http:// on a non-loopback host."})
    cors = env.get("CORS_ORIGIN", "").strip()
    if cors == "*" or "*" in [c.strip() for c in cors.split(",")]:
        findings.append({"id": "ST-007", "severity": "HIGH", "key": "CORS_ORIGIN",
                         "msg": "CORS_ORIGIN allows wildcard '*'; restrict to explicit trusted origins."})
    return findings

def self_test():
    vuln = """
    export APP_KEYS="tobemodified,123456" # default
    API_TOKEN_SALT="secret"
    ADMIN_JWT_SECRET="secret"
    TRANSFER_TOKEN_SALT="secret"
    JWT_SECRET="secret"
    NODE_ENV=development
    DATABASE_CLIENT=sqlite
    DATABASE_HOST=db.prod.example.com
    DATABASE_SSL=false
    DATABASE_PASSWORD=admin
    PUBLIC_URL=http://cms.example.com
    CORS_ORIGIN=*
    """
    hardened = """
    APP_KEYS="K9#vP2!mX8qR4zL7wN1cB5tY,Q3$jH6@dF9sM2kW8pV4nC7xZ"
    API_TOKEN_SALT="a8F3#kP9!mQ2zW7xL4cR6vN1"
    ADMIN_JWT_SECRET="B7$tY4@nM9qK2wP5xR8cV1jL"
    TRANSFER_TOKEN_SALT="C6%rD8&hJ3sL9pW2mN5vK4xQ"
    JWT_SECRET="D5^gF7*kN2wQ8mP4zL9cR3vT"
    NODE_ENV=production
    DATABASE_CLIENT=postgres
    DATABASE_HOST=db.prod.example.com
    DATABASE_SSL=true
    DATABASE_PASSWORD="S9#xM2!vP7qK4wL8nR"
    PUBLIC_URL=https://cms.example.com
    CORS_ORIGIN=https://app.example.com
    """
    f_vuln = audit_env(parse_env_text(vuln))
    f_hard = audit_env(parse_env_text(hardened))
    print(f"Strapi self-test: vuln={len(f_vuln)} findings, hardened={len(f_hard)} findings")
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
