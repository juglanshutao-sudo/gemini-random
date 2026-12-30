#!/usr/bin/env python3
"""Static security configuration auditor for Metabase .env files."""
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

    enc = env.get("MB_ENCRYPTION_SECRET_KEY", "")
    if not enc:
        add("MB-001", "CRITICAL", "MB_ENCRYPTION_SECRET_KEY is unset; stored DB credentials are not encrypted at rest.", "Generate a 32+ byte base64 key and inject via secret manager.")
    elif not is_secret_ref(enc) and len(enc) < 24:
        add("MB-002", "CRITICAL", "MB_ENCRYPTION_SECRET_KEY is too short (<24 chars).", "Use a 32+ byte high-entropy encryption key.")

    db_pw = env.get("MB_DB_PASS", "")
    if db_pw and not is_secret_ref(db_pw):
        add("MB-003", "HIGH", "Plaintext MB_DB_PASS hardcoded in .env.", "Inject MB_DB_PASS via ${MB_DB_PASS} or secret mount.")

    db_uri = env.get("MB_DB_CONNECTION_URI", "")
    uri_prod = any(db_uri.lower().startswith(p) for p in ("postgres://", "postgresql://", "mysql://", "mariadb://"))
    if env.get("MB_DB_TYPE", "h2").lower() == "h2" and not uri_prod:
        add("MB-004", "HIGH", "Embedded H2 application database is unsafe for production (data loss & weak isolation).", "Migrate Metabase app DB to PostgreSQL or MySQL.")
    if db_uri:
        m_pw = re.search(r"://[^:/@]+:([^@]+)@", db_uri)
        if m_pw and not is_secret_ref(m_pw.group(1)):
            add("MB-003", "HIGH", "Plaintext database password embedded in MB_DB_CONNECTION_URI.", "Inject credentials via secret manager instead of inline URI password.")

    if env.get("MB_SITE_URL", "").lower().startswith("http://"):
        add("MB-005", "HIGH", "MB_SITE_URL uses cleartext http://.", "Set MB_SITE_URL=https://bi.example.com behind TLS.")

    if env.get("MB_SESSION_COOKIE_SAMESITE", "lax").lower() == "none":
        add("MB-006", "MEDIUM", "MB_SESSION_COOKIE_SAMESITE=none increases cross-site request exposure.", "Use 'lax' or 'strict' unless embedded cross-site with strict CSP.")

    if env.get("MB_ENABLE_PUBLIC_SHARING", "false").lower() in {"true", "1", "yes"}:
        add("MB-007", "MEDIUM", "MB_ENABLE_PUBLIC_SHARING=true allows unauthenticated public dashboard links.", "Disable public sharing unless explicitly required.")

    pen = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(pen[x["severity"]] for x in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


def run_self_test():
    vuln = """MB_ENCRYPTION_SECRET_KEY=short
MB_DB_TYPE=h2
MB_DB_PASS=secret123
MB_SITE_URL=http://bi.example.com
MB_SESSION_COOKIE_SAMESITE=none
MB_ENABLE_PUBLIC_SHARING=true"""
    hard = """MB_ENCRYPTION_SECRET_KEY=${MB_ENC_KEY}
MB_DB_TYPE=postgres
MB_DB_PASS=${MB_DB_PASS}
MB_SITE_URL=https://bi.example.com
MB_SESSION_COOKIE_SAMESITE=lax
MB_ENABLE_PUBLIC_SHARING=false"""
    rv, rh = audit_env(vuln), audit_env(hard)
    assert rv["finding_count"] == 6 and rv["score"] == 14, f"Vuln fail: {rv}"
    assert rh["finding_count"] == 0 and rh["score"] == 100, f"Hard fail: {rh}"
    print("[PASS] Metabase .env auditor self-test (2/2 assertions)")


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
