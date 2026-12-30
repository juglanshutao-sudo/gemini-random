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
    if is_weak_secret(env.get("AP_ENCRYPTION_KEY", ""), 32):
        f.append(Finding("APCS-001", "CRITICAL", "AP_ENCRYPTION_KEY", "AP_ENCRYPTION_KEY is missing or weak (<32 hex chars).", "Generate 16-byte/32-hex random key."))
    if is_weak_secret(env.get("AP_JWT_SECRET", ""), 32):
        f.append(Finding("APCS-002", "CRITICAL", "AP_JWT_SECRET", "AP_JWT_SECRET is missing or weak (<32 chars).", "Generate >=32-char random JWT secret."))
    if not env.get("AP_FRONTEND_URL", "").lower().startswith("https://"):
        f.append(Finding("APCS-003", "HIGH", "AP_FRONTEND_URL", "AP_FRONTEND_URL does not enforce https://.", "Use https:// for AP_FRONTEND_URL."))
    if db_pw_weak(env.get("AP_POSTGRES_PASSWORD", "")):
        f.append(Finding("APCS-004", "CRITICAL", "AP_POSTGRES_PASSWORD", "PostgreSQL password is missing or weak.", "Set >=12-char random AP_POSTGRES_PASSWORD."))
    if env.get("AP_POSTGRES_USE_SSL", "").lower() != "true":
        f.append(Finding("APCS-005", "HIGH", "AP_POSTGRES_USE_SSL", "PostgreSQL TLS is not enabled.", "Set AP_POSTGRES_USE_SSL=true."))
    if db_pw_weak(env.get("AP_REDIS_PASSWORD", "")) or env.get("AP_REDIS_USE_SSL", "").lower() != "true":
        f.append(Finding("APCS-006", "HIGH", "AP_REDIS_PASSWORD", "Redis lacks TLS or strong (>=12-char) password.", "Set AP_REDIS_USE_SSL=true and strong AP_REDIS_PASSWORD."))
    if env.get("AP_EXECUTION_MODE", "").upper() not in ("SANDBOXED", "SANDBOX_CODE_ONLY"):
        f.append(Finding("APCS-007", "CRITICAL", "AP_EXECUTION_MODE", "Code steps run UNSANDBOXED on host process.", "Set AP_EXECUTION_MODE=SANDBOXED or SANDBOX_CODE_ONLY."))
    if env.get("AP_SIGN_UP_ENABLED", "").lower() == "true":
        f.append(Finding("APCS-008", "MEDIUM", "AP_SIGN_UP_ENABLED", "Open user signup is enabled.", "Set AP_SIGN_UP_ENABLED=false for private automation instances."))
    if env.get("AP_TELEMETRY_ENABLED", "").lower() == "true":
        f.append(Finding("APCS-009", "LOW", "AP_TELEMETRY_ENABLED", "Telemetry reporting is enabled.", "Set AP_TELEMETRY_ENABLED=false if strict air-gap privacy is required."))
    return [asdict(x) for x in f]

def run_self_test():
    bad = """
AP_ENCRYPTION_KEY=changeme
AP_JWT_SECRET=secret
AP_FRONTEND_URL=http://ap.local
AP_POSTGRES_PASSWORD=activepieces
AP_POSTGRES_USE_SSL=false
AP_REDIS_PASSWORD=123
AP_REDIS_USE_SSL=false
AP_EXECUTION_MODE=UNSANDBOXED
AP_SIGN_UP_ENABLED=true
AP_TELEMETRY_ENABLED=true
"""
    good = """
AP_ENCRYPTION_KEY=1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d
AP_JWT_SECRET=9f8e7d6c5b4a39281706f5e4d3c2b1a09f8e7d6c
AP_FRONTEND_URL=https://flows.corp.example
AP_POSTGRES_PASSWORD=DbStr0ng!P@ss9981
AP_POSTGRES_USE_SSL=true
AP_REDIS_PASSWORD=R3d1sStr0ng!P@ss88
AP_REDIS_USE_SSL=true
AP_EXECUTION_MODE=SANDBOX_CODE_ONLY
AP_SIGN_UP_ENABLED=false
AP_TELEMETRY_ENABLED=false
"""
    assert len(audit_env(bad)) == 9
    assert len(audit_env(good)) == 0
    print("PASS: Activepieces .env auditor self-test passed (insecure=9, hardened=0, UNSANDBOXED blocked).")

def main():
    ap = argparse.ArgumentParser(description="Activepieces .env security auditor")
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
