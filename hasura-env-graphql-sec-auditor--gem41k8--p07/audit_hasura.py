#!/usr/bin/env python3
"""Hasura GraphQL Engine .env Static Security Auditor."""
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

WEAK = {"myadminsecretkey", "changeme", "secret", "admin", "hasura", "password"}

def audit_env(raw: str) -> dict:
    env = parse_env(raw)
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    adm = env.get("HASURA_GRAPHQL_ADMIN_SECRET", "")
    if not adm:
        add("HS-001", "CRITICAL", "HASURA_GRAPHQL_ADMIN_SECRET is unset; GraphQL metadata & data APIs are unauthenticated.", "Set a high-entropy HASURA_GRAPHQL_ADMIN_SECRET.")
    elif not is_env_ref(adm) and (len(adm) < 20 or len(set(adm)) < 6 or adm.lower() in WEAK):
        add("HS-002", "CRITICAL", "HASURA_GRAPHQL_ADMIN_SECRET is weak or default.", "Use a 32+ char random secret via secret manager.")

    if env.get("HASURA_GRAPHQL_ENABLE_CONSOLE", "false").lower() in {"true", "1", "yes"}:
        add("HS-003", "HIGH", "HASURA_GRAPHQL_ENABLE_CONSOLE=true exposes admin UI in production.", "Set HASURA_GRAPHQL_ENABLE_CONSOLE=false and use Hasura CLI migrations.")

    if env.get("HASURA_GRAPHQL_DEV_MODE", "false").lower() in {"true", "1", "yes"}:
        add("HS-004", "HIGH", "HASURA_GRAPHQL_DEV_MODE=true leaks internal SQL/stack traces in GraphQL errors.", "Disable HASURA_GRAPHQL_DEV_MODE=false.")

    cors = env.get("HASURA_GRAPHQL_CORS_DOMAIN", "")
    cors_items = [c.strip() for c in cors.split(",") if c.strip()]
    if "*" in cors_items:
        add("HS-005", "MEDIUM", "HASURA_GRAPHQL_CORS_DOMAIN=* permits cross-origin requests from any domain.", "Restrict CORS to explicit trusted origins.")

    if env.get("HASURA_GRAPHQL_UNAUTHORIZED_ROLE", "").strip():
        add("HS-006", "MEDIUM", "HASURA_GRAPHQL_UNAUTHORIZED_ROLE allows unauthenticated GraphQL queries.", "Verify row-level permissions or unset unauthorized role.")

    db_url = env.get("HASURA_GRAPHQL_DATABASE_URL", "")
    m_db = re.search(r"://[^:@/]+:([^@/]+)@", db_url) if db_url else None
    if m_db and not is_env_ref(db_url) and not is_env_ref(m_db.group(1)):
        add("HS-007", "HIGH", "HASURA_GRAPHQL_DATABASE_URL contains an inline plaintext database password.", "Inject database credentials via secret ref.")

    pen = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(pen[x["severity"]] for x in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}

VULN = """
HASURA_GRAPHQL_ADMIN_SECRET=myadminsecretkey
HASURA_GRAPHQL_ENABLE_CONSOLE=true # temp
HASURA_GRAPHQL_DEV_MODE=true
HASURA_GRAPHQL_CORS_DOMAIN=*
HASURA_GRAPHQL_UNAUTHORIZED_ROLE=anonymous
HASURA_GRAPHQL_DATABASE_URL=postgres://postgres:postgrespassword@db:5432/app
"""
HARD = """
HASURA_GRAPHQL_ADMIN_SECRET=${HASURA_ADMIN_SECRET}
HASURA_GRAPHQL_ENABLE_CONSOLE=false
HASURA_GRAPHQL_DEV_MODE=false
HASURA_GRAPHQL_CORS_DOMAIN=https://app.example.com
HASURA_GRAPHQL_DATABASE_URL=${HASURA_DB_URL}
"""

def run_self_test():
    rv = audit_env(VULN)
    rh = audit_env(HARD)
    v_ids = {x["id"] for x in rv["findings"]}
    assert {"HS-002", "HS-003", "HS-004", "HS-005", "HS-006", "HS-007"}.issubset(v_ids), rv
    assert rh["finding_count"] == 0 and rh["score"] == 100, rh
    print("[PASS] Hasura GraphQL .env auditor self-test (2/2 assertions)")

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
