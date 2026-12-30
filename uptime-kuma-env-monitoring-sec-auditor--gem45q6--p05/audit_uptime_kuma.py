#!/usr/bin/env python3
"""Offline production security auditor for Uptime Kuma .env / Docker environment configs."""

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


def _is_broad_proxy(val):
    v = (val or "").strip().lower()
    if not v or v in ("false", "0", "no"):
        return False
    if v in ("true", "*", "yes") or (v.isdigit() and int(v) > 0):
        return True
    for tok in re.split(r"[\s,]+", v):
        if not tok:
            continue
        if tok == "*":
            return True
        try:
            net = ipaddress.ip_network(tok, strict=False)
            if net.prefixlen <= 1:
                return True
        except ValueError:
            pass
    return False

def audit_env(text):
    env = parse_env(text)
    findings = []
    if env.get("UPTIME_KUMA_DISABLE_FRAME_SAMEORIGIN", "").lower() in ("1", "true", "yes"):
        findings.append(("UK-001", "HIGH", "UPTIME_KUMA_DISABLE_FRAME_SAMEORIGIN enabled (clickjacking risk)."))
    host = env.get("UPTIME_KUMA_HOST", "").strip().strip("[]")
    if host:
        try:
            if ipaddress.ip_address(host).is_unspecified:
                findings.append(("UK-002", "HIGH", f"UPTIME_KUMA_HOST binds to unspecified address {host}."))
        except ValueError:
            findings.append(("UK-002", "MEDIUM", f"Invalid UPTIME_KUMA_HOST value: {host}."))
    if is_http_non_local(env.get("UPTIME_KUMA_BASE_URL", "")):
        findings.append(("UK-003", "HIGH", "UPTIME_KUMA_BASE_URL uses plaintext HTTP on non-loopback host."))
    if env.get("UPTIME_KUMA_DB_TYPE", "").lower() in ("mariadb", "mysql"):
        if is_weak_secret(env.get("UPTIME_KUMA_DB_PASSWORD", ""), min_len=12, min_unique=6):
            findings.append(("UK-004", "CRITICAL", "Weak or missing UPTIME_KUMA_DB_PASSWORD for external DB."))
    elif env.get("DATABASE_URL") and db_url_has_weak_pw(env.get("DATABASE_URL", "")):
        findings.append(("UK-004", "CRITICAL", "Weak or missing password in DATABASE_URL."))
    if env.get("NODE_TLS_REJECT_UNAUTHORIZED", "") == "0":
        findings.append(("UK-005", "CRITICAL", "NODE_TLS_REJECT_UNAUTHORIZED=0 disables TLS verification globally."))
    if _is_broad_proxy(env.get("UPTIME_KUMA_TRUST_PROXY", "")):
        findings.append(("UK-006", "HIGH", f"Overly permissive UPTIME_KUMA_TRUST_PROXY={env.get('UPTIME_KUMA_TRUST_PROXY')}."));
    if env.get("UPTIME_KUMA_LOG_LEVEL", "").lower() in ("debug", "trace"):
        findings.append(("UK-007", "MEDIUM", "Verbose UPTIME_KUMA_LOG_LEVEL may leak webhook secrets."))
    return findings

def self_test():
    vuln = '''
export	UPTIME_KUMA_DISABLE_FRAME_SAMEORIGIN="true" # quoted inline comment
UPTIME_KUMA_HOST=0.0.0.0	# tab comment
UPTIME_KUMA_BASE_URL="http://status.example.com" # comment
UPTIME_KUMA_DB_TYPE=mariadb
UPTIME_KUMA_DB_PASSWORD="password123"
NODE_TLS_REJECT_UNAUTHORIZED='0 ' # trailing space in quotes
UPTIME_KUMA_TRUST_PROXY=1
UPTIME_KUMA_LOG_LEVEL=debug
'''
    hardened = '''
UPTIME_KUMA_DISABLE_FRAME_SAMEORIGIN=false
UPTIME_KUMA_HOST=127.0.0.1
UPTIME_KUMA_BASE_URL=https://status.example.com
UPTIME_KUMA_DB_TYPE=mariadb
UPTIME_KUMA_DB_PASSWORD="X9!kQ2#vL7@pR4&mN8*z"
NODE_TLS_REJECT_UNAUTHORIZED=1
UPTIME_KUMA_TRUST_PROXY=127.0.0.1
UPTIME_KUMA_LOG_LEVEL=info
'''
    vf, hf = audit_env(vuln), audit_env(hardened)
    assert len(vf) == 7, f"Expected 7 vuln findings, got {len(vf)}: {vf}"
    assert len(hf) == 0, f"Expected 0 hardened findings, got {len(hf)}: {hf}"
    assert not is_http_non_local("http://[::ffff:127.0.0.1]:3001")
    assert db_url_has_weak_pw("mysql://u:a%20b%20c%20d%20e@db:3306/kuma")
    print(f"Uptime Kuma auditor --self-test PASS: vuln={len(vf)}, hardened={len(hf)}")

if __name__ == "__main__":
    if "--self-test" in sys.argv or len(sys.argv) < 2:
        self_test()
    else:
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            for fid, sev, msg in audit_env(f.read()):
                print(f"[{sev}] {fid}: {msg}")
