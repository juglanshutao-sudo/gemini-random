import argparse, json, re, sys
from urllib.parse import urlparse
from pathlib import Path

def parse_env(raw: str) -> dict[str, str]:
    env = {}
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        if s.startswith("export "):
            s = s[7:].strip()
        k, v = s.split("=", 1)
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        else:
            v = v.split(" #", 1)[0].strip()
        env[k.strip()] = v
    return env

def is_secret_ref(val: str) -> bool:
    return bool(re.match(r"^\$\{[A-Za-z0-9_.-]+\}$", val)) or val.startswith("file://")

def audit_nocodb_env(raw: str) -> dict:
    env = parse_env(raw)
    findings = []
    def add(fid, sev, msg, fix):
        findings.append({"id": fid, "severity": sev, "message": msg, "remediation": fix})

    jwt = env.get("NC_AUTH_JWT_SECRET", "")
    if not jwt:
        add("NCDB-001", "CRITICAL", "NC_AUTH_JWT_SECRET is unset (ephemeral/weak JWT signing).", "Set a 32+ char high-entropy NC_AUTH_JWT_SECRET.")
    elif not is_secret_ref(jwt) and (len(jwt) < 32 or jwt.lower() in {"secret", "changeme", "nocodb", "password"}):
        add("NCDB-002", "CRITICAL", "NC_AUTH_JWT_SECRET is short (<32 chars) or placeholder.", "Generate a 32+ char random secret.")

    nc_db = env.get("NC_DB", "")
    if not nc_db or nc_db.lower().startswith("sqlite"):
        add("NCDB-003", "MEDIUM", "NC_DB uses default SQLite; PostgreSQL/MySQL is recommended for production.", "Configure NC_DB with PostgreSQL/MySQL.")
    else:
        m_qp = re.search(r"(?:^|[?&])p=([^&]+)", nc_db)
        m_uri = re.search(r"://[^:/@]+:([^@]+)@", nc_db)
        pw_val = (m_qp.group(1) if m_qp else (m_uri.group(1) if m_uri else ""))
        if pw_val and not is_secret_ref(pw_val):
            add("NCDB-004", "HIGH", "Plaintext database password embedded in NC_DB connection string.", "Inject NC_DB via secret manager or ${NC_DB}.")

    if env.get("NC_ALLOW_LOCAL_HOOKS", "false").lower() in {"true", "1", "yes"}:
        add("NCDB-005", "CRITICAL", "NC_ALLOW_LOCAL_HOOKS=true enables SSRF to localhost/internal metadata endpoints.", "Set NC_ALLOW_LOCAL_HOOKS=false.")
    if env.get("NC_PUBLIC_URL", "").lower().startswith("http://"):
        add("NCDB-006", "HIGH", "NC_PUBLIC_URL uses cleartext http://.", "Set NC_PUBLIC_URL=https://db.example.com.")
    redis_url = env.get("NC_REDIS_URL", "")
    if redis_url and not is_secret_ref(redis_url):
        pr = urlparse(redis_url)
        if pr.scheme == "redis" or not pr.password:
            add("NCDB-007", "MEDIUM", "NC_REDIS_URL lacks TLS (rediss://) or has missing/empty password.", "Use rediss:// with a strong password.")

    pen = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(pen[f["severity"]] for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}

def run_self_test():
    vuln = "NC_AUTH_JWT_SECRET=nocodb\nNC_DB=pg://db:5432?u=root&p=hunter2&d=noco\nNC_ALLOW_LOCAL_HOOKS=true\nNC_PUBLIC_URL=http://noco.local\nNC_REDIS_URL=redis://redis:6379\n"
    hard = "NC_AUTH_JWT_SECRET=${NC_JWT_SECRET}\nNC_DB=${NC_DB}\nNC_ALLOW_LOCAL_HOOKS=false\nNC_PUBLIC_URL=https://noco.example.com\nNC_REDIS_URL=rediss://:strong@redis:6379\n"
    rv, rh = audit_nocodb_env(vuln), audit_nocodb_env(hard)
    assert rv["finding_count"] == 5 and rv["score"] < 20, f"Vuln failed: {rv}"
    assert rh["finding_count"] == 0 and rh["score"] == 100, f"Hard failed: {rh}"
    print("[PASS] NocoDB .env auditor self-test (2/2 assertions)")

def main():
    ap = argparse.ArgumentParser(description="NocoDB .env Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test(); return
    if not args.file:
        ap.print_help(); sys.exit(2)
    print(json.dumps(audit_nocodb_env(Path(args.file).read_text(encoding="utf-8")), indent=2))

if __name__ == "__main__":
    main()
