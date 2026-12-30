import argparse, json, re, sys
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

def audit_outline_env(raw: str) -> dict:
    env = parse_env(raw)
    findings = []
    def add(fid, sev, msg, fix):
        findings.append({"id": fid, "severity": sev, "message": msg, "remediation": fix})

    for key, fid in [("SECRET_KEY", "OL-001"), ("UTILS_SECRET", "OL-002")]:
        v = env.get(key, "")
        if not v:
            add(fid, "CRITICAL", f"{key} is missing.", f"Generate a 64-hex random string for {key}.")
        elif not is_secret_ref(v) and (len(v) < 32 or len(set(v)) < 8 or v.lower() in {"secret", "changeme", "outline", "password"}):
            add(fid, "CRITICAL", f"{key} is weak/short (<32 chars) or default placeholder.", f"Use openssl rand -hex 32 for {key}.")

    if env.get("URL", "").lower().startswith("http://"):
        add("OL-003", "HIGH", "URL uses cleartext http://.", "Set URL=https://wiki.example.com.")
    if env.get("FORCE_HTTPS", "true").lower() in {"false", "0", "no"}:
        add("OL-004", "HIGH", "FORCE_HTTPS=false allows unencrypted HTTP traffic.", "Set FORCE_HTTPS=true in production.")
    if env.get("PGSSLMODE", "").lower() in {"disable", "allow", "prefer"}:
        add("OL-005", "MEDIUM", "PGSSLMODE=disable transmits PostgreSQL traffic without TLS.", "Use PGSSLMODE=require or verify-full.")
    db_url = env.get("DATABASE_URL", "")
    m_pw = re.search(r"://[^:/@]+:([^@]+)@", db_url)
    if m_pw and not is_secret_ref(m_pw.group(1)):
        add("OL-006", "HIGH", "Plaintext database password embedded in DATABASE_URL.", "Inject DATABASE_URL via secret manager or ${DATABASE_URL}.")
    if env.get("LOG_LEVEL", "").lower() == "debug":
        add("OL-007", "LOW", "LOG_LEVEL=debug may leak session tokens or document payloads.", "Use LOG_LEVEL=info or warn.")

    pen = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(pen[f["severity"]] for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}

def run_self_test():
    vuln = "SECRET_KEY=changeme\nUTILS_SECRET=short\nURL=http://wiki.local\nFORCE_HTTPS=false\nPGSSLMODE=disable\nDATABASE_URL=postgres://outline:pass123@db:5432/outline\nLOG_LEVEL=debug\n"
    hard = "SECRET_KEY=${OUTLINE_SECRET_KEY}\nUTILS_SECRET=${OUTLINE_UTILS_SECRET}\nURL=https://wiki.example.com\nFORCE_HTTPS=true\nPGSSLMODE=require\nDATABASE_URL=${DATABASE_URL}\nLOG_LEVEL=info\n"
    rv, rh = audit_outline_env(vuln), audit_outline_env(hard)
    assert rv["finding_count"] == 7 and rv["score"] == 0, f"Vuln failed: {rv}"
    assert rh["finding_count"] == 0 and rh["score"] == 100, f"Hard failed: {rh}"
    print("[PASS] Outline .env auditor self-test (2/2 assertions)")

def main():
    ap = argparse.ArgumentParser(description="Outline Wiki .env Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test(); return
    if not args.file:
        ap.print_help(); sys.exit(2)
    print(json.dumps(audit_outline_env(Path(args.file).read_text(encoding="utf-8")), indent=2))

if __name__ == "__main__":
    main()
