#!/usr/bin/env python3
"""Offline production security auditor for Plausible Analytics .env configs."""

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


def audit_env(text):
    env = parse_env(text)
    findings = []
    if is_weak_secret(env.get("SECRET_KEY_BASE", ""), min_len=64, min_unique=16):
        findings.append(("PL-001", "CRITICAL", "SECRET_KEY_BASE missing, too short (<64 chars), or low entropy."))
    if is_weak_secret(env.get("TOTP_VAULT_KEY", ""), min_len=32, min_unique=12):
        findings.append(("PL-002", "CRITICAL", "TOTP_VAULT_KEY missing, too short (<32 chars), or low entropy."))
    if is_http_non_local(env.get("BASE_URL", "")):
        findings.append(("PL-003", "HIGH", "BASE_URL uses plaintext HTTP on non-loopback host."))
    if env.get("DISABLE_REGISTRATION", "").lower() not in ("true", "invite_only"):
        findings.append(("PL-004", "HIGH", "DISABLE_REGISTRATION is not set to true or invite_only."))
    if db_url_has_weak_pw(env.get("DATABASE_URL", "")):
        findings.append(("PL-005", "CRITICAL", "DATABASE_URL has missing or weak password."))
    ch_url = env.get("CLICKHOUSE_DATABASE_URL", "")
    if ch_url and (db_url_has_weak_pw(ch_url) or is_http_non_local(ch_url)):
        findings.append(("PL-006", "HIGH", "CLICKHOUSE_DATABASE_URL has weak password or plaintext HTTP on non-loopback host."))
    if env.get("SMTP_HOST_ADDR") and env.get("SMTP_HOST_SSL_ENABLED", "").lower() not in ("true", "1", "yes"):
        findings.append(("PL-007", "MEDIUM", "SMTP_HOST_SSL_ENABLED is not enabled for configured SMTP server."))
    return findings

def self_test():
    vuln = '''
SECRET_KEY_BASE=shortsecret
TOTP_VAULT_KEY="changeme" # inline
BASE_URL="http://analytics.example.com" # comment
DISABLE_REGISTRATION=false
DATABASE_URL=postgres://plausible:123456@db:5432/plausible
CLICKHOUSE_DATABASE_URL=http://clickhouse:X9!kQ2vL7pR4mN8z@ch:8123/plausible
SMTP_HOST_ADDR=smtp.example.com
SMTP_HOST_SSL_ENABLED=false
'''
    hardened = '''
SECRET_KEY_BASE="9xK2#mP7!vQ4@rT8$wZ1%nB6^cF3&hJ5*kL0(pM9)qR2+sV4=yX7-uA1_eD8~gN3"
TOTP_VAULT_KEY="A7!kM9#pQ2@vR5$wZ8%nB1^cF4&hJ6*xL"
BASE_URL=https://analytics.example.com
DISABLE_REGISTRATION=invite_only
DATABASE_URL=postgres://plausible:X9!kQ2vL7pR4mN8z@db:5432/plausible
CLICKHOUSE_DATABASE_URL=https://clickhouse:M4@tY8qW2nK9bV6c@ch:8443/plausible
SMTP_HOST_ADDR=smtp.example.com
SMTP_HOST_SSL_ENABLED=1
'''
    vf, hf = audit_env(vuln), audit_env(hardened)
    assert len(vf) == 7, f"Expected 7 vuln findings, got {len(vf)}: {vf}"
    assert len(hf) == 0, f"Expected 0 hardened findings, got {len(hf)}: {hf}"
    print(f"Plausible auditor --self-test PASS: vuln={len(vf)}, hardened={len(hf)}")

if __name__ == "__main__":
    if "--self-test" in sys.argv or len(sys.argv) < 2:
        self_test()
    else:
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            for fid, sev, msg in audit_env(f.read()):
                print(f"[{sev}] {fid}: {msg}")
