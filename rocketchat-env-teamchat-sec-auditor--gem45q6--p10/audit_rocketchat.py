#!/usr/bin/env python3
"""Offline production security auditor for Rocket.Chat .env configs."""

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
    if is_http_non_local(env.get("ROOT_URL", "")):
        findings.append(("RC-001", "HIGH", "ROOT_URL uses plaintext HTTP on non-loopback host."))
    if db_url_has_weak_pw(env.get("MONGO_URL", "")):
        findings.append(("RC-002", "CRITICAL", "MONGO_URL has missing or weak password."))
    if env.get("ADMIN_PASS") and is_weak_secret(env.get("ADMIN_PASS", ""), min_len=14, min_unique=8):
        findings.append(("RC-003", "CRITICAL", "Initial ADMIN_PASS is weak or default."))
    bind = env.get("BIND_IP", "").strip().strip("[]")
    if bind:
        try:
            if ipaddress.ip_address(bind).is_unspecified:
                findings.append(("RC-004", "HIGH", f"BIND_IP binds to unspecified interface {bind}."))
        except ValueError:
            findings.append(("RC-004", "MEDIUM", f"Invalid BIND_IP: {bind}."))
    mail = env.get("MAIL_URL", "").strip().lower()
    if mail.startswith("smtp://"):
        findings.append(("RC-005", "HIGH", "MAIL_URL uses plaintext smtp:// instead of smtps://."))
    if env.get("OVERWRITE_SETTING_Accounts_RegistrationForm", "").strip().lower() == "public":
        findings.append(("RC-006", "HIGH", "Public account self-registration is enabled."))
    if env.get("NODE_TLS_REJECT_UNAUTHORIZED", "").strip() == "0":
        findings.append(("RC-007", "CRITICAL", "NODE_TLS_REJECT_UNAUTHORIZED=0 disables TLS verification."))
    return findings

def self_test():
    vuln = '''
ROOT_URL=http://chat.example.com
MONGO_URL=mongodb://mongo:27017/rocketchat
ADMIN_PASS=admin123456
BIND_IP=0.0.0.0
MAIL_URL="smtp://user:pass@mail.example.com:25" # inline comment
OVERWRITE_SETTING_Accounts_RegistrationForm='Public '
NODE_TLS_REJECT_UNAUTHORIZED="0" # bad
'''
    hardened = '''
ROOT_URL=https://chat.example.com
MONGO_URL=mongodb://rcuser:X9!kQ2vL7pR4mN8z@mongo:27017/rocketchat?tls=true
ADMIN_PASS="K8!mP3#vQ9@rT5$wZ2"
BIND_IP=127.0.0.1
MAIL_URL=smtps://user:M4@tY8qW2nK9bV6c@mail.example.com:465
OVERWRITE_SETTING_Accounts_RegistrationForm=Disabled
NODE_TLS_REJECT_UNAUTHORIZED=1
'''
    vf, hf = audit_env(vuln), audit_env(hardened)
    assert len(vf) == 7, f"Expected 7 vuln findings, got {len(vf)}: {vf}"
    assert len(hf) == 0, f"Expected 0 hardened findings, got {len(hf)}: {hf}"
    print(f"Rocket.Chat auditor --self-test PASS: vuln={len(vf)}, hardened={len(hf)}")

if __name__ == "__main__":
    if "--self-test" in sys.argv or len(sys.argv) < 2:
        self_test()
    else:
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            for fid, sev, msg in audit_env(f.read()):
                print(f"[{sev}] {fid}: {msg}")
