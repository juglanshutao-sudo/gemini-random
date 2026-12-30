#!/usr/bin/env python3
"""Forgejo self-hosted Git platform .env production security configuration auditor."""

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
    if is_weak_secret(env.get("FORGEJO__security__SECRET_KEY", ""), 24) or is_weak_secret(env.get("FORGEJO__security__INTERNAL_TOKEN", ""), 24):
        findings.append({"id": "FJ-001", "severity": "CRITICAL", "key": "FORGEJO__security__SECRET_KEY/INTERNAL_TOKEN",
                         "msg": "SECRET_KEY and INTERNAL_TOKEN must both be strong secrets (>=24 chars)."})
    if env.get("FORGEJO__security__INSTALL_LOCK", "").strip().lower() not in ("true", "1", "yes"):
        findings.append({"id": "FJ-002", "severity": "CRITICAL", "key": "FORGEJO__security__INSTALL_LOCK",
                         "msg": "INSTALL_LOCK is not true, exposing the web installer endpoint."})
    if env.get("FORGEJO__service__DISABLE_REGISTRATION", "").strip().lower() not in ("true", "1", "yes"):
        findings.append({"id": "FJ-003", "severity": "MEDIUM", "key": "FORGEJO__service__DISABLE_REGISTRATION",
                         "msg": "DISABLE_REGISTRATION is not true; public self-registration is open."})
    rurl = env.get("FORGEJO__server__ROOT_URL", "").strip()
    if rurl:
        u = urlparse(rurl)
        if u.scheme == "http" and not is_loopback_host(u.hostname or ""):
            findings.append({"id": "FJ-004", "severity": "HIGH", "key": "FORGEJO__server__ROOT_URL",
                             "msg": "ROOT_URL uses plaintext http:// on a non-loopback domain."})
    raw_db_host = env.get("FORGEJO__database__HOST", "").strip()
    db_host = (urlparse(f"//{raw_db_host}").hostname or "") if raw_db_host else ""
    db_pass = env.get("FORGEJO__database__PASSWD", "").strip()
    db_ssl = env.get("FORGEJO__database__SSL_MODE", "").strip().lower()
    if is_weak_secret(db_pass, 12) or (db_host and not is_loopback_host(db_host) and db_ssl not in ("require", "verify-ca", "verify-full")):
        findings.append({"id": "FJ-005", "severity": "HIGH", "key": "FORGEJO__database__PASSWD/SSL_MODE",
                         "msg": "Database password is weak or SSL_MODE=disable on a remote host."})
    wh = env.get("FORGEJO__webhook__ALLOWED_HOST_LIST", "").strip()
    wh_items = [x.strip().lower() for x in wh.split(",") if x.strip()]
    if any(x in ("*", "private", "loopback") for x in wh_items):
        findings.append({"id": "FJ-006", "severity": "HIGH", "key": "FORGEJO__webhook__ALLOWED_HOST_LIST",
                         "msg": "ALLOWED_HOST_LIST='*' permits SSRF to internal metadata/private networks."})
    if env.get("FORGEJO__session__COOKIE_SECURE", "").strip().lower() not in ("true", "1", "yes"):
        findings.append({"id": "FJ-007", "severity": "HIGH", "key": "FORGEJO__session__COOKIE_SECURE",
                         "msg": "COOKIE_SECURE is not true; session cookies may leak over plaintext HTTP."})
    return findings

def self_test():
    vuln = """
    FORGEJO__security__SECRET_KEY=forgejo
    FORGEJO__security__INTERNAL_TOKEN=test
    FORGEJO__security__INSTALL_LOCK=false
    FORGEJO__service__DISABLE_REGISTRATION=false
    FORGEJO__server__ROOT_URL=http://git.example.com
    FORGEJO__database__HOST=db.example.com:5432
    FORGEJO__database__PASSWD=123456
    FORGEJO__database__SSL_MODE=disable
    FORGEJO__webhook__ALLOWED_HOST_LIST=*
    FORGEJO__session__COOKIE_SECURE=false
    """
    hardened = """
    FORGEJO__security__SECRET_KEY="F9#kP3!mX7qR2wL8vC5bT1yH6jD"
    FORGEJO__security__INTERNAL_TOKEN="I8$vL4@nM9qK2wP6xR3cT7jH1sF"
    FORGEJO__security__INSTALL_LOCK=true
    FORGEJO__service__DISABLE_REGISTRATION=true
    FORGEJO__server__ROOT_URL=https://git.example.com
    FORGEJO__database__HOST=db.example.com:5432
    FORGEJO__database__PASSWD="D9#xM4!vK7qW2nR5sL"
    FORGEJO__database__SSL_MODE=require
    FORGEJO__webhook__ALLOWED_HOST_LIST=external
    FORGEJO__session__COOKIE_SECURE=true
    """
    f_vuln = audit_env(parse_env_text(vuln))
    f_hard = audit_env(parse_env_text(hardened))
    print(f"Forgejo self-test: vuln={len(f_vuln)} findings, hardened={len(f_hard)} findings")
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
