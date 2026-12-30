#!/usr/bin/env python3
"""Static security configuration auditor for Directus .env files."""
import argparse, json, re, sys
from pathlib import Path

def parse_env(raw: str) -> dict:
    env = {}
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        env[k] = v
    return env


def is_secret_ref(val: str) -> bool:
    v = val.strip()
    return bool(re.match(r"^\$\{[A-Za-z0-9_]+\}$|^\$[A-Za-z0-9_]+$", v)) or v.startswith(("file://", "env://"))


def audit_env(raw: str) -> dict:
    env = parse_env(raw)
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    secret = env.get("SECRET", "")
    if not secret:
        add("DIR-001", "CRITICAL", "SECRET is missing; JWT signing cannot be secured.", "Set a 32+ char high-entropy SECRET via secret manager.")
    elif not is_secret_ref(secret) and (len(secret) < 32 or secret.lower() in {"replace-with-secure-random-value", "secret", "changeme", "directus", "password", "admin"}):
        add("DIR-002", "CRITICAL", "SECRET is weak, short (<32 chars), or default placeholder.", "Generate a 32+ char random SECRET.")

    adm_pw = env.get("ADMIN_PASSWORD", "")
    if adm_pw and not is_secret_ref(adm_pw):
        add("DIR-003", "HIGH", "Plaintext ADMIN_PASSWORD hardcoded in .env.", "Remove ADMIN_PASSWORD after bootstrap or inject via ${ADMIN_PASSWORD}.")

    db_pw = env.get("DB_PASSWORD", "")
    if db_pw and not is_secret_ref(db_pw):
        add("DIR-004", "HIGH", "Plaintext DB_PASSWORD hardcoded in .env.", "Inject via ${DB_PASSWORD} or secret mount.")

    if env.get("CORS_ENABLED", "false").lower() in {"true", "1", "yes"}:
        origins = [x.strip() for x in env.get("CORS_ORIGIN", "").split(",") if x.strip()]
        if "true" in [o.lower() for o in origins] or "*" in origins:
            add("DIR-005", "HIGH", "CORS_ORIGIN reflects all origins ('true' or '*') while CORS_ENABLED=true.", "Restrict CORS_ORIGIN to explicit trusted HTTPS origins.")

    if env.get("REFRESH_TOKEN_COOKIE_SECURE", "true").lower() in {"false", "0", "no"}:
        add("DIR-006", "HIGH", "REFRESH_TOKEN_COOKIE_SECURE=false exposes refresh cookies over HTTP.", "Set REFRESH_TOKEN_COOKIE_SECURE=true behind HTTPS.")

    if env.get("PUBLIC_URL", "").lower().startswith("http://"):
        add("DIR-007", "MEDIUM", "PUBLIC_URL uses cleartext http://.", "Serve Directus over https://.")

    if env.get("LOG_LEVEL", "").lower() in {"debug", "trace"}:
        add("DIR-008", "LOW", "LOG_LEVEL=debug/trace may leak tokens or SQL queries in logs.", "Set LOG_LEVEL=info or warn in production.")

    pen = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(pen[x["severity"]] for x in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


def run_self_test():
    vuln = """SECRET=replace-with-secure-random-value
ADMIN_PASSWORD=admin123
DB_PASSWORD=pgpass
CORS_ENABLED=true
CORS_ORIGIN=https://app.example.com,*
REFRESH_TOKEN_COOKIE_SECURE=false
PUBLIC_URL=http://cms.example.com
LOG_LEVEL=trace"""
    hard = """SECRET=${DIRECTUS_SECRET}
DB_PASSWORD=${DB_PASS}
CORS_ENABLED=true
CORS_ORIGIN=https://app.example.com
REFRESH_TOKEN_COOKIE_SECURE=true
PUBLIC_URL=https://cms.example.com
LOG_LEVEL=info"""
    rv, rh = audit_env(vuln), audit_env(hard)
    assert rv["finding_count"] == 7 and rv["score"] == 4, f"Vuln fail: {rv}"
    assert rh["finding_count"] == 0 and rh["score"] == 100, f"Hard fail: {rh}"
    print("[PASS] Directus .env auditor self-test (2/2 assertions)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        run_self_test(); return
    res = audit_env(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(1 if res["finding_count"] > 0 else 0)


if __name__ == "__main__":
    main()
