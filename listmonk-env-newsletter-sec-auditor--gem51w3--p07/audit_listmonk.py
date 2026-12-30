#!/usr/bin/env python3
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from urllib.parse import urlparse, parse_qs, unquote

@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str

def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        elif " #" in v:
            v = v.split(" #", 1)[0].strip()
        env[k] = v
    return env

def is_weak_secret(val: str, min_len: int = 32) -> bool:
    if not val or len(val) < min_len:
        return True
    lo = val.lower()
    if lo in ("changeme", "secret", "password", "default", "example", "test", "123456", "replace"):
        return True
    if any(b in lo for b in ("changeme", "replace_me", "your_secret", "example_secret", "12345678", "password123")):
        return True
    if len(set(val)) < 8:
        return True
    return False

def db_pw_weak(pw: str) -> bool:
    return (not pw) or len(pw) < 12 or pw.lower() in ("postgres", "password", "admin", "root", "secret", "changeme", "formbricks", "appflowy", "listmonk", "activepieces")

def sslmode_ok(url: str) -> bool:
    qs = parse_qs(urlparse(url).query)
    modes = [m.lower() for m in qs.get("sslmode", [])]
    return bool(modes) and modes[-1] in ("require", "verify-ca", "verify-full")

def audit_env(text: str):
    env = parse_env(text)
    f = []
    if is_weak_secret(env.get("LISTMONK_app__admin_password", ""), 14):
        f.append(Finding("LMONK-001", "CRITICAL", "LISTMONK_app__admin_password", "Admin password is missing or weak (<14 chars).", "Set strong >=14-char LISTMONK_app__admin_password."))
    if env.get("LISTMONK_app__admin_username", "").lower() in ("", "listmonk", "admin", "root"):
        f.append(Finding("LMONK-002", "MEDIUM", "LISTMONK_app__admin_username", "Default admin username is used.", "Use a non-default admin username."))
    addr = env.get("LISTMONK_app__address", "")
    if addr.startswith("0.0.0.0:") or addr.startswith("[::]:") or addr.startswith(":"):
        f.append(Finding("LMONK-003", "MEDIUM", "LISTMONK_app__address", "Listmonk binds directly to all interfaces (0.0.0.0).", "Bind to 127.0.0.1:9000 behind a TLS reverse proxy."))
    if db_pw_weak(env.get("LISTMONK_db__password", "")):
        f.append(Finding("LMONK-004", "CRITICAL", "LISTMONK_db__password", "PostgreSQL password is missing or weak.", "Set strong >=12-char LISTMONK_db__password."))
    if env.get("LISTMONK_db__ssl_mode", "").lower() not in ("require", "verify-ca", "verify-full"):
        f.append(Finding("LMONK-005", "HIGH", "LISTMONK_db__ssl_mode", "PostgreSQL ssl_mode is not in (require, verify-ca, verify-full).", "Set LISTMONK_db__ssl_mode=verify-full."))
    if not env.get("LISTMONK_app__public_url", "").lower().startswith("https://"):
        f.append(Finding("LMONK-006", "HIGH", "LISTMONK_app__public_url", "Public URL does not enforce https://.", "Set LISTMONK_app__public_url=https://news.example.com."))
    if env.get("LISTMONK_app__enable_public_archive", "").lower() == "true" and env.get("LISTMONK_app__enable_public_subscription_page", "").lower() == "true":
        f.append(Finding("LMONK-007", "LOW", "LISTMONK_app__enable_public_archive", "Both public archive and subscription page are exposed.", "Disable public archive if lists contain internal mailings."))
    if env.get("LISTMONK_smtp__tls_type", "").upper() not in ("TLS", "STARTTLS"):
        f.append(Finding("LMONK-008", "HIGH", "LISTMONK_smtp__tls_type", "SMTP TLS is disabled (NONE).", "Set LISTMONK_smtp__tls_type=TLS or STARTTLS."))
    return [asdict(x) for x in f]

def run_self_test():
    bad = """
LISTMONK_app__admin_username=listmonk
LISTMONK_app__admin_password=listmonk
LISTMONK_app__address=0.0.0.0:9000
LISTMONK_db__password=listmonk
LISTMONK_db__ssl_mode=disable
LISTMONK_app__public_url=http://news.local
LISTMONK_app__enable_public_archive=true
LISTMONK_app__enable_public_subscription_page=true
LISTMONK_smtp__tls_type=NONE
"""
    good = """
LISTMONK_app__admin_username=ops_mailer_42
LISTMONK_app__admin_password=Str0ng!Adm1nPass#2026
LISTMONK_app__address=127.0.0.1:9000
LISTMONK_db__password=DbStr0ng!P@ss9981
LISTMONK_db__ssl_mode=verify-full
LISTMONK_app__public_url=https://news.corp.example
LISTMONK_app__enable_public_archive=false
LISTMONK_app__enable_public_subscription_page=true
LISTMONK_smtp__tls_type=STARTTLS
"""
    assert len(audit_env(bad)) == 8
    assert len(audit_env(good)) == 0
    print("PASS: Listmonk .env auditor self-test passed (insecure=8, hardened=0, ssl_mode=disable blocked).")

def main():
    ap = argparse.ArgumentParser(description="Listmonk .env security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        run_self_test(); return 0
    with open(args.file, encoding="utf-8") as fh:
        res = audit_env(fh.read())
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 1 if any(r["severity"] in ("CRITICAL", "HIGH") for r in res) else 0

if __name__ == "__main__":
    sys.exit(main())
