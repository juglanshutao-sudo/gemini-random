#!/usr/bin/env python3
"""Authentik Identity Provider .env Static Security Auditor."""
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

def is_secret_ref(val: str) -> bool:
    return is_env_ref(val) or val.strip().startswith(("file://", "env://"))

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

WEAK = {"changeme", "secret", "password", "authentik", "test", "default", "1234567890123456"}

def audit_env(raw: str) -> dict:
    env = parse_env(raw)
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    sk = env.get("AUTHENTIK_SECRET_KEY", "")
    if not sk:
        add("AK-001", "CRITICAL", "AUTHENTIK_SECRET_KEY is missing.", "Generate a 60+ char random key via `openssl rand -base64 60`.")
    elif not is_secret_ref(sk) and (len(sk) < 32 or len(set(sk)) < 6 or sk.lower() in WEAK):
        add("AK-002", "CRITICAL", "AUTHENTIK_SECRET_KEY is short or low-entropy.", "Use a 60-character cryptographically random secret.")

    pg_pw = env.get("AUTHENTIK_POSTGRESQL__PASSWORD", "")
    if pg_pw and not is_secret_ref(pg_pw):
        add("AK-003", "HIGH", "AUTHENTIK_POSTGRESQL__PASSWORD is hardcoded in plaintext.", "Inject via ${PG_PASS} or file:// secret.")

    if env.get("AUTHENTIK_DEBUG", "false").lower() in {"true", "1", "yes"}:
        add("AK-004", "CRITICAL", "AUTHENTIK_DEBUG=true enables Django debug tracebacks.", "Set AUTHENTIK_DEBUG=false in production.")

    if env.get("AUTHENTIK_ERROR_REPORTING__ENABLED", "false").lower() in {"true", "1", "yes"}:
        add("AK-005", "LOW", "External Sentry error reporting is enabled.", "Set AUTHENTIK_ERROR_REPORTING__ENABLED=false for strict data residency.")

    http_bind = env.get("AUTHENTIK_LISTEN__HTTP", "")
    if http_bind and not is_loopback(http_bind):
        add("AK-006", "MEDIUM", f"AUTHENTIK_LISTEN__HTTP exposes plaintext listener on {http_bind}.", "Bind to 127.0.0.1:9000 behind TLS ingress.")

    if env.get("AUTHENTIK_LOG_LEVEL", "").lower() in {"debug", "trace"}:
        add("AK-007", "LOW", "AUTHENTIK_LOG_LEVEL=debug may log sensitive auth metadata.", "Use info or warning.")

    pen = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(pen[x["severity"]] for x in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}

VULN = """
AUTHENTIK_SECRET_KEY=changeme
AUTHENTIK_POSTGRESQL__PASSWORD=pgpass
AUTHENTIK_DEBUG=true # dev
AUTHENTIK_ERROR_REPORTING__ENABLED=true
AUTHENTIK_LISTEN__HTTP=0.0.0.0:9000
AUTHENTIK_LOG_LEVEL=debug
"""
HARD = """
AUTHENTIK_SECRET_KEY=${AUTHENTIK_SECRET_KEY_REF}
AUTHENTIK_POSTGRESQL__PASSWORD=${PG_PASSWORD}
AUTHENTIK_DEBUG=false
AUTHENTIK_ERROR_REPORTING__ENABLED=false
AUTHENTIK_LISTEN__HTTP=127.0.0.1:9000
AUTHENTIK_LOG_LEVEL=warning
"""

def run_self_test():
    rv = audit_env(VULN)
    rh = audit_env(HARD)
    v_ids = {x["id"] for x in rv["findings"]}
    assert {"AK-002", "AK-003", "AK-004", "AK-005", "AK-006", "AK-007"}.issubset(v_ids), rv
    assert rh["finding_count"] == 0 and rh["score"] == 100, rh
    print("[PASS] Authentik .env auditor self-test (2/2 assertions)")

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
