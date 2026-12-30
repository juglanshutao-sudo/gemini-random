#!/usr/bin/env python3
"""Offline production security auditor for Umami Analytics .env configs."""

import ipaddress
import re
import sys
from urllib.parse import urlparse, unquote

def parse_env(text):
    """State-machine .env parser handling export[\t ], paired/escaped quotes, and inline comments."""
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        line = re.sub(r"^export[ \t]+", "", line)
        if "=" not in line:
            continue
        k, v_raw = line.split("=", 1)
        k = k.strip()
        s = v_raw.lstrip()
        if not s:
            env[k] = ""
            continue
        if s[0] in ("'", '"'):
            quote = s[0]
            buf = []
            i = 1
            while i < len(s):
                ch = s[i]
                if ch == "\\" and quote == '"' and i + 1 < len(s):
                    buf.append(s[i + 1])
                    i += 2
                    continue
                if ch == quote:
                    break
                buf.append(ch)
                i += 1
            val = "".join(buf).strip()
        else:
            # Strip unquoted inline comment preceded by whitespace (space or tab)
            val = re.split(r"[ \t]+#", s, maxsplit=1)[0].strip()
        env[k] = val
    return env

def is_loopback_host(host):
    if not host:
        return False
    h = host.strip().lower().strip("[]")
    if h == "localhost":
        return True
    try:
        ip = ipaddress.ip_address(h)
        if ip.is_loopback:
            return True
        if getattr(ip, "ipv4_mapped", None) is not None and ip.ipv4_mapped.is_loopback:
            return True
        return False
    except ValueError:
        return False

def is_http_non_local(url_str):
    if not url_str:
        return False
    try:
        p = urlparse(url_str.strip())
    except ValueError:
        return True
    if (p.scheme or "").lower() != "http":
        return False
    return not is_loopback_host(p.hostname)

def is_weak_secret(val, min_len=24, min_unique=8):
    v = (val or "").strip()
    if not v or len(v) < min_len:
        return True
    low = v.lower()
    if any(tok in low for tok in ("changeme", "secret", "password", "example", "default", "123456", "replace")):
        return True
    return len(set(v)) < min_unique

def db_url_has_weak_pw(url_str):
    if not url_str:
        return False
    try:
        p = urlparse(url_str.strip())
        pw = p.password
    except ValueError:
        return True
    if pw is None:
        return True
    return is_weak_secret(unquote(pw), min_len=12, min_unique=6)


def _is_plaintext_remote_redis(url_str):
    try:
        p = urlparse(url_str.strip())
    except ValueError:
        return True
    return (p.scheme or "").lower() == "redis" and not is_loopback_host(p.hostname)

def audit_env(text):
    env = parse_env(text)
    findings = []
    if is_weak_secret(env.get("APP_SECRET", ""), min_len=32, min_unique=12):
        findings.append(("UM-001", "CRITICAL", "APP_SECRET is missing, short (<32 chars), or low entropy."))
    if db_url_has_weak_pw(env.get("DATABASE_URL", "")):
        findings.append(("UM-002", "CRITICAL", "DATABASE_URL has missing or weak password."))
    frames = [t for t in re.split(r"[\s,]+", env.get("ALLOWED_FRAME_URLS", "")) if t]
    if "*" in frames:
        findings.append(("UM-003", "HIGH", "ALLOWED_FRAME_URLS contains wildcard '*'."))
    if any(is_http_non_local(env.get(k, "")) for k in ("APP_URL", "NEXT_PUBLIC_APP_URL", "TRACKER_SCRIPT_URL")):
        findings.append(("UM-004", "HIGH", "APP_URL / NEXT_PUBLIC_APP_URL / TRACKER_SCRIPT_URL uses plaintext HTTP."))
    rurl = env.get("REDIS_URL", "")
    if rurl and (db_url_has_weak_pw(rurl) or _is_plaintext_remote_redis(rurl)):
        findings.append(("UM-005", "HIGH", "REDIS_URL has weak password or plaintext redis:// on non-loopback host."))
    if env.get("DISABLE_LOGIN", "").lower() in ("1", "true", "yes"):
        findings.append(("UM-006", "CRITICAL", "DISABLE_LOGIN=true exposes analytics dashboard without auth."))
    if env.get("DEBUG", "").strip().lower() not in ("", "0", "false", "off", "no"):
        findings.append(("UM-007", "MEDIUM", "DEBUG logging is enabled in production environment."))
    return findings

def self_test():
    vuln = '''
APP_SECRET=replace-me-with-a-random-string
DATABASE_URL=postgresql://umami:umami@db:5432/umami
ALLOWED_FRAME_URLS="https://ok.example.com,*"
TRACKER_SCRIPT_URL="http://stats.example.com/script.js" # inline
REDIS_URL=redis://user:X9!kQ2vL7pR4mN8z@redis:6379
DISABLE_LOGIN=true
DEBUG=umami:*
'''
    hardened = '''
APP_SECRET="K8!mP3#vQ9@rT5$wZ2%nB7^cF1&hJ4*xL6"
DATABASE_URL=postgresql://umami:X9!kQ2vL7pR4mN8z@db:5432/umami
ALLOWED_FRAME_URLS="https://portal.example.com"
APP_URL=https://stats.example.com
REDIS_URL=rediss://:R7@tY9qW3nK5bV2cX@redis:6379
DISABLE_LOGIN=false
DEBUG=FALSE
'''
    vf, hf = audit_env(vuln), audit_env(hardened)
    assert len(vf) == 7, f"Expected 7 vuln findings, got {len(vf)}: {vf}"
    assert len(hf) == 0, f"Expected 0 hardened findings, got {len(hf)}: {hf}"
    print(f"Umami auditor --self-test PASS: vuln={len(vf)}, hardened={len(hf)}")

if __name__ == "__main__":
    if "--self-test" in sys.argv or len(sys.argv) < 2:
        self_test()
    else:
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            for fid, sev, msg in audit_env(f.read()):
                print(f"[{sev}] {fid}: {msg}")
