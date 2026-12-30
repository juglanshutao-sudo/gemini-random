#!/usr/bin/env python3
"""Vaultwarden .env / Docker Compose Static Security Auditor."""
import argparse, ipaddress, json, re, sys

def is_loopback(addr: str) -> bool:
    s = addr.strip()
    if not s:
        return False
    try:
        return ipaddress.ip_address(s.strip("[]")).is_loopback
    except ValueError:
        pass
    if s.startswith(":"):
        return False
    host = s.rsplit(":", 1)[0].strip("[]") if ":" in s else s
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False

def is_env_ref(val: str) -> bool:
    return bool(re.fullmatch(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}|\$[A-Za-z_][A-Za-z0-9_]*", val.strip()))

def parse_env(raw: str) -> dict:
    env = {}
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        if s.startswith("export "):
            s = s[7:].strip()
        k, v = s.split("=", 1)
        v = v.strip()
        if not (v.startswith('"') or v.startswith("'")):
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        else:
            q = v[0]
            end = v.find(q, 1)
            if end != -1:
                v = v[1:end]
        env[k.strip()] = v
    return env

def audit_env(raw: str) -> dict:
    env = parse_env(raw)
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    token = env.get("ADMIN_TOKEN", "")
    if token and not is_env_ref(token) and not env.get("ADMIN_TOKEN_FILE", ""):
        if token.startswith(("$argon2i$", "$argon2d$")):
            add("VW-001", "MEDIUM", "ADMIN_TOKEN uses legacy Argon2i/Argon2d instead of Argon2id.", "Re-hash ADMIN_TOKEN with `vaultwarden hash` ($argon2id$...).")
        elif not token.startswith("$argon2id$"):
            add("VW-001", "CRITICAL", "ADMIN_TOKEN is stored as plaintext instead of an Argon2id PHC hash.", "Hash ADMIN_TOKEN with `vaultwarden hash` ($argon2id$...) or inject via secret manager.")
        elif len(token) < 40:
            add("VW-002", "HIGH", "ADMIN_TOKEN Argon2 string appears truncated or malformed.", "Regenerate full Argon2id PHC string.")

    if env.get("SIGNUPS_ALLOWED", "true").lower() in {"true", "1", "yes"}:
        add("VW-003", "HIGH", "SIGNUPS_ALLOWED is enabled (default true); public account creation is open.", "Set SIGNUPS_ALLOWED=false after initial onboarding.")

    domain = env.get("DOMAIN", "")
    if domain.lower().startswith("http://"):
        add("VW-004", "CRITICAL", f"DOMAIN uses cleartext http:// ({domain}); WebCrypto vault APIs require HTTPS.", "Configure TLS termination and set DOMAIN=https://vault.example.com.")

    bind = env.get("ROCKET_ADDRESS", "")
    if bind and not is_loopback(bind):
        add("VW-005", "MEDIUM", f"ROCKET_ADDRESS binds non-loopback interface ({bind}) directly.", "Bind ROCKET_ADDRESS=127.0.0.1 behind a TLS reverse proxy.")

    smtp_pw = env.get("SMTP_PASSWORD", "")
    if smtp_pw and not is_env_ref(smtp_pw) and not env.get("SMTP_PASSWORD_FILE", ""):
        add("VW-006", "HIGH", "SMTP_PASSWORD is hardcoded in plaintext.", "Use ${SMTP_PASSWORD} or Docker secret file.")

    if env.get("SHOW_PASSWORD_HINT", "false").lower() in {"true", "1", "yes"}:
        add("VW-007", "MEDIUM", "SHOW_PASSWORD_HINT=true exposes master password hints on the login page.", "Set SHOW_PASSWORD_HINT=false.")

    if env.get("LOG_LEVEL", "").lower() in {"debug", "trace"}:
        add("VW-008", "LOW", "Verbose LOG_LEVEL enabled in production.", "Set LOG_LEVEL=warn or info.")

    pen = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(pen[x["severity"]] for x in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}

VULN = """
ADMIN_TOKEN=my-secret-admin-token # temp
SIGNUPS_ALLOWED=true
DOMAIN=http://vault.corp.local
ROCKET_ADDRESS=0.0.0.0
SMTP_PASSWORD=supersecret
SHOW_PASSWORD_HINT=true
LOG_LEVEL=debug
"""
HARD = """
ADMIN_TOKEN=$argon2id$v=19$m=65540,t=3,p=4$abcdefghijklmnop$1234567890abcdefghijklmnopqrstuvwxyz123456
SIGNUPS_ALLOWED=false
DOMAIN=https://vault.example.com
ROCKET_ADDRESS=127.0.0.1
SMTP_PASSWORD=${VW_SMTP_PASS}
SHOW_PASSWORD_HINT=false
LOG_LEVEL=warn
"""

def run_self_test():
    rv = audit_env(VULN)
    rh = audit_env(HARD)
    v_ids = {x["id"] for x in rv["findings"]}
    assert {"VW-001", "VW-003", "VW-004", "VW-005", "VW-006", "VW-007", "VW-008"}.issubset(v_ids), rv
    assert rh["finding_count"] == 0 and rh["score"] == 100, rh
    assert is_loopback("::1") and not is_loopback("0.0.0.0")
    print("[PASS] Vaultwarden .env auditor self-test (2/2 assertions)")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        run_self_test()
    else:
        with open(args.file, "r", encoding="utf-8") as f:
            print(json.dumps(audit_env(f.read()), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
