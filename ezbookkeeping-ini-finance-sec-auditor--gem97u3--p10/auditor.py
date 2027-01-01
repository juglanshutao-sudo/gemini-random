#!/usr/bin/env python3
"""ezBookkeeping (app.ini) Self-Hosted Personal Finance Security Auditor."""
import configparser, json, re, sys
from pathlib import Path

WEAK_SECRETS = {"", "ezbookkeeping", "secret", "changeme", "default", "password", "123456"}

def _clean_ini_val(raw: str) -> str:
    v = raw.strip()
    if not v:
        return ""
    if v[0] in ("'", '"'):
        q = v[0]
        end = v.find(q, 1)
        if end != -1:
            return v[1:end]
        return v[1:]
    # Strip whitespace-preceded inline comments (# or ;) without breaking passwords containing '#'
    return re.sub(r"\s+[#;].*$", "", v).strip()

def _extract_host(addr: str) -> str:
    a = addr.strip()
    if a.startswith("["):
        end = a.find("]")
        return a[1:end].lower() if end != -1 else a.lower()
    if a.count(":") == 1:
        return a.split(":", 1)[0].strip().lower()
    return a.lower()

def audit_ezbookkeeping_ini(text: str) -> dict:
    cp = configparser.ConfigParser(interpolation=None)
    cp.read_string(text)
    findings = []
    def add(rule_id, sev, msg, fix):
        findings.append({"id": rule_id, "severity": sev, "message": msg, "remediation": fix})
    def get(sec, key, default=""):
        return _clean_ini_val(cp.get(sec, key, fallback=default))
    def getbool(sec, key, default=False):
        return get(sec, key, str(default)).lower() in ("true", "1", "yes", "on")

    # EZ-001: Weak or default security.secret_key (JWT signing key)
    sec_key = get("security", "secret_key")
    if len(sec_key) < 32 or sec_key.lower() in WEAK_SECRETS:
        add("EZ-001", "CRITICAL", f"[security] secret_key is missing, default, or too short (len={len(sec_key)} < 32); JWT tokens can be forged.", "Generate a >=32-byte cryptographically random secret_key.")

    # EZ-002: Public open registration enabled on personal finance server
    if getbool("user", "enable_register", False):
        add("EZ-002", "HIGH", "[user] enable_register = true allows arbitrary public signups on a self-hosted finance server.", "Set enable_register = false after creating your personal account(s).")

    # EZ-003: Cleartext HTTP protocol bound on non-loopback address (strip optional port)
    proto = get("server", "protocol", "http").lower()
    addr = get("server", "http_addr", "0.0.0.0")
    if proto == "http" and _extract_host(addr) not in ("127.0.0.1", "localhost", "::1"):
        add("EZ-003", "HIGH", f"[server] protocol=http exposed on {addr}; financial credentials/ledger traffic may traverse cleartext.", "Bind http_addr=127.0.0.1 behind a TLS reverse proxy or set protocol=https with valid cert_file/cert_key_file.")

    # EZ-004/EZ-005: Database password missing or weak SSL mode for remote DB
    db_type = get("database", "type", "sqlite3").lower()
    if db_type in ("mysql", "postgres", "postgresql"):
        db_pass = get("database", "passwd")
        if len(db_pass) < 12 or db_pass.lower() in WEAK_SECRETS:
            add("EZ-004", "CRITICAL", f"[database] {db_type} passwd is weak or shorter than 12 chars.", "Use a strong >=16-char database password.")
        ssl_mode = get("database", "ssl_mode", "disable").lower()
        db_host = get("database", "host", "127.0.0.1")
        if ssl_mode in ("disable", "allow", "prefer") and _extract_host(db_host) not in ("127.0.0.1", "localhost", "::1"):
            add("EZ-005", "MEDIUM", f"[database] Remote {db_type} host ({db_host}) uses weak ssl_mode={ssl_mode}.", "Enable TLS (ssl_mode=require or verify-full) for remote database connections.")

    # EZ-006: Two-factor authentication disabled
    if cp.has_option("auth", "enable_two_factor") and not getbool("auth", "enable_two_factor", True):
        add("EZ-006", "HIGH", "[auth] enable_two_factor = false disables TOTP 2FA protection for financial accounts.", "Set enable_two_factor = true.")

    # EZ-007: Excessive JWT token lifetime (> 7 days = 604800s)
    exp_raw = get("security", "token_expired_time", "0")
    if exp_raw.isdigit() and int(exp_raw) > 604800:
        add("EZ-007", "MEDIUM", f"[security] token_expired_time={exp_raw}s (>7 days) widens stolen-token replay window.", "Keep token_expired_time <= 86400s (24h) or <= 604800s (7d).")

    # EZ-008: Debug logging enabled in production
    if get("log", "level", "info").lower() == "debug":
        add("EZ-008", "LOW", "[log] level=debug may record sensitive request parameters or financial metadata.", "Set [log] level = info or warn in production.")

    weights = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}

def _self_test():
    insecure = """
[server]
protocol = http ; cleartext
http_addr = 0.0.0.0

[database]
type = postgres
host = localhost.attacker.com:5432
passwd = ezbookkeeping
ssl_mode = prefer

[security]
secret_key = ezbookkeeping
token_expired_time = 2592000

[user]
enable_register = true # open signup

[auth]
enable_two_factor = false

[log]
level = debug
"""
    r1 = audit_ezbookkeeping_ini(insecure)
    ids1 = {f["id"] for f in r1["findings"]}
    assert ids1 == {"EZ-001", "EZ-002", "EZ-003", "EZ-004", "EZ-005", "EZ-006", "EZ-007", "EZ-008"}, ids1

    hardened = """
[server]
protocol = http
http_addr = 127.0.0.1:8080

[database]
type = postgres
host = [::1]:5432
passwd = R8#vN3$kP9@mW2!qL6
ssl_mode = require

[security]
secret_key = 4a9e8b2c7d1f6053a8c4e2b9d7f10365e8a2c4b6
token_expired_time = 86400

[user]
enable_register = false

[auth]
enable_two_factor = true

[log]
level = info ; production level
"""
    r2 = audit_ezbookkeeping_ini(hardened)
    assert r2["total_findings"] == 0 and r2["score"] == 100, r2
    print(f"EZBOOKKEEPING_SELFTEST_PASS insecure_score={r1['score']} findings={r1['total_findings']} hardened_score={r2['score']}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        _self_test()
    elif len(sys.argv) > 1:
        print(json.dumps(audit_ezbookkeeping_ini(Path(sys.argv[1]).read_text(encoding="utf-8")), indent=2, ensure_ascii=False))
    else:
        _self_test()
