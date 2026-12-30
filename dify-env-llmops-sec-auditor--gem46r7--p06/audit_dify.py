#!/usr/bin/env python3
"""Dify open-source LLMOps platform .env production security configuration auditor."""

import argparse
import ipaddress
import json
import re
from urllib.parse import urlparse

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
    if is_weak_secret(env.get("SECRET_KEY", ""), 32):
        findings.append({"id": "DF-001", "severity": "CRITICAL", "key": "SECRET_KEY",
                         "msg": "SECRET_KEY is weak, default, or shorter than 32 characters."})
    for uk in ("CONSOLE_API_URL", "APP_API_URL", "SERVICE_API_URL"):
        uval = env.get(uk, "").strip()
        if uval:
            u = urlparse(uval)
            if u.scheme == "http" and not is_loopback_host(u.hostname or ""):
                findings.append({"id": "DF-002", "severity": "HIGH", "key": uk,
                                 "msg": f"{uk} uses plaintext http:// on a non-loopback host."})
    db_pw, rd_pw = env.get("DB_PASSWORD", "").strip(), env.get("REDIS_PASSWORD", "").strip()
    if is_weak_secret(db_pw, 12) or is_weak_secret(rd_pw, 12) or db_pw == rd_pw:
        findings.append({"id": "DF-003", "severity": "CRITICAL", "key": "DB_PASSWORD/REDIS_PASSWORD",
                         "msg": "DB_PASSWORD and REDIS_PASSWORD must be distinct strong secrets (>=12 chars)."})
    if env.get("DEBUG", "").strip().lower() in ("true", "1", "yes") or env.get("FLASK_DEBUG", "").strip().lower() in ("true", "1", "yes"):
        findings.append({"id": "DF-004", "severity": "HIGH", "key": "DEBUG/FLASK_DEBUG",
                         "msg": "DEBUG or FLASK_DEBUG is enabled in production."})
    if is_weak_secret(env.get("SANDBOX_API_KEY", ""), 16):
        findings.append({"id": "DF-005", "severity": "CRITICAL", "key": "SANDBOX_API_KEY",
                         "msg": "SANDBOX_API_KEY uses default ('dify-sandbox') or weak value, risking RCE."})
    if is_weak_secret(env.get("CODE_EXECUTION_API_KEY", ""), 16):
        findings.append({"id": "DF-006", "severity": "HIGH", "key": "CODE_EXECUTION_API_KEY",
                         "msg": "CODE_EXECUTION_API_KEY is default or weak (<16 chars)."})
    for ck in ("CONSOLE_CORS_ALLOW_ORIGINS", "WEB_API_CORS_ALLOW_ORIGINS"):
        cv = env.get(ck, "").strip()
        if cv == "*" or "*" in [x.strip() for x in cv.split(",")]:
            findings.append({"id": "DF-007", "severity": "HIGH", "key": ck,
                             "msg": f"{ck} allows wildcard '*'; restrict to trusted origins."})
    return findings

def self_test():
    vuln = """
    SECRET_KEY=sk-9f73s3ljTXVcMT3Blb3ljTqtsKiGHXVcMT3BlbkFJLK7U
    CONSOLE_API_URL=http://dify.example.com
    DB_PASSWORD=difyai123456
    REDIS_PASSWORD=difyai123456
    DEBUG=true
    SANDBOX_API_KEY=dify-sandbox
    CODE_EXECUTION_API_KEY=dify-sandbox
    CONSOLE_CORS_ALLOW_ORIGINS=*
    """
    hardened = """
    SECRET_KEY="Z9#kL4!mP8qR2wX6vN1cB5tY7hJ3sD0fG2pK8nM4xV"
    CONSOLE_API_URL=https://dify.example.com
    DB_PASSWORD="P8#vK3!mQ9zW2xL7nR"
    REDIS_PASSWORD="R7$tN4@kM2wP9qX5vL"
    DEBUG=false
    FLASK_DEBUG=false
    SANDBOX_API_KEY="S4^hJ8*nK2pQ9mW6xL3vR7cT"
    CODE_EXECUTION_API_KEY="C5&gF9%jL3rN7qP2wM8xK4vZ"
    CONSOLE_CORS_ALLOW_ORIGINS=https://console.example.com
    WEB_API_CORS_ALLOW_ORIGINS=https://app.example.com
    """
    f_vuln = audit_env(parse_env_text(vuln))
    f_hard = audit_env(parse_env_text(hardened))
    print(f"Dify self-test: vuln={len(f_vuln)} findings, hardened={len(f_hard)} findings")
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
