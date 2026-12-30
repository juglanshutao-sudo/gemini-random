#!/usr/bin/env python3
"""Static security configuration auditor for Immich .env files."""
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

    db_pw = env.get("DB_PASSWORD", "")
    if not db_pw:
        add("IMM-001", "CRITICAL", "DB_PASSWORD is missing.", "Set a strong DB_PASSWORD via secret manager.")
    elif not is_secret_ref(db_pw):
        if db_pw.lower() in {"postgres", "immich", "changeme", "password"} or len(db_pw) < 12:
            add("IMM-002", "CRITICAL", "DB_PASSWORD uses default/weak value (e.g. 'postgres').", "Generate a 24+ char random password and inject via ${DB_PASSWORD}.")
        else:
            add("IMM-003", "HIGH", "DB_PASSWORD is hardcoded in plaintext inside .env.", "Use ${DB_PASSWORD} or Docker secret file.")

    jwt = env.get("JWT_SECRET", "")
    if jwt and not is_secret_ref(jwt) and len(jwt) < 32:
        add("IMM-004", "CRITICAL", "JWT_SECRET is weak/short (<32 chars).", "Use a 32+ char high-entropy JWT_SECRET.")

    redis_pw = env.get("REDIS_PASSWORD", "")
    if not redis_pw:
        add("IMM-005", "MEDIUM", "REDIS_PASSWORD is not configured; Redis queue lacks authentication.", "Configure REDIS_PASSWORD and enable requirepass on Redis.")
    elif not is_secret_ref(redis_pw):
        sev = "CRITICAL" if (len(redis_pw) < 12 or redis_pw.lower() in {"redis", "password", "immich", "changeme"}) else "HIGH"
        add("IMM-006", sev, "REDIS_PASSWORD is weak/default or hardcoded in plaintext.", "Inject a strong 16+ char REDIS_PASSWORD via ${REDIS_PASSWORD}.")

    if env.get("IMMICH_LOG_LEVEL", "").lower() in {"debug", "verbose"}:
        add("IMM-007", "LOW", "IMMICH_LOG_LEVEL=debug/verbose may expose EXIF/location metadata in logs.", "Set IMMICH_LOG_LEVEL=log or warn in production.")

    if env.get("IMMICH_TELEMETRY_INCLUDE", "").strip().lower() == "all":
        add("IMM-008", "LOW", "IMMICH_TELEMETRY_INCLUDE=all exports full internal metrics; ensure metrics port is not public.", "Bind telemetry port to localhost or restrict scrape access.")

    pen = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(pen[x["severity"]] for x in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


def run_self_test():
    vuln = """DB_PASSWORD=postgres
JWT_SECRET=shortkey
IMMICH_LOG_LEVEL=debug
IMMICH_TELEMETRY_INCLUDE=all"""
    hard = """DB_PASSWORD=${IMMICH_DB_PASS}
JWT_SECRET=${IMMICH_JWT_SECRET}
REDIS_PASSWORD=${IMMICH_REDIS_PASS}
IMMICH_LOG_LEVEL=log"""
    rv, rh = audit_env(vuln), audit_env(hard)
    assert rv["finding_count"] == 5 and rv["score"] == 36, f"Vuln fail: {rv}"
    assert rh["finding_count"] == 0 and rh["score"] == 100, f"Hard fail: {rh}"
    print("[PASS] Immich .env auditor self-test (2/2 assertions)")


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
