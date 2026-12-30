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
    return bool(re.match(r"^\$\{[A-Za-z0-9_.-]+\}$", val))

def audit_paperless_env(raw: str) -> dict:
    env = parse_env(raw)
    findings = []
    def add(fid, sev, msg, fix):
        findings.append({"id": fid, "severity": sev, "message": msg, "remediation": fix})

    sk = env.get("PAPERLESS_SECRET_KEY", "")
    if not sk:
        add("PL-001", "CRITICAL", "PAPERLESS_SECRET_KEY is missing (falls back to insecure default).", "Set a 50+ char high-entropy PAPERLESS_SECRET_KEY.")
    elif not is_secret_ref(sk) and (len(sk) < 32 or sk.lower() in {"change-me", "changeme", "paperless", "secret"}):
        add("PL-002", "CRITICAL", "PAPERLESS_SECRET_KEY is weak/short (<32 chars) or default placeholder.", "Generate a 50+ char random key.")

    if env.get("PAPERLESS_URL", "").lower().startswith("http://"):
        add("PL-003", "HIGH", "PAPERLESS_URL uses cleartext http://.", "Set PAPERLESS_URL=https://docs.example.com.")
    adm_pw = env.get("PAPERLESS_ADMIN_PASSWORD", "")
    if adm_pw and not is_secret_ref(adm_pw):
        add("PL-004", "HIGH", "Plaintext PAPERLESS_ADMIN_PASSWORD hardcoded in .env.", "Remove after initial bootstrap or inject via secret manager.")
    db_pw = env.get("PAPERLESS_DBPASS", "")
    if db_pw and not is_secret_ref(db_pw):
        add("PL-005", "HIGH", "Plaintext PAPERLESS_DBPASS hardcoded in .env.", "Inject via ${PAPERLESS_DBPASS} or Docker secrets.")
    cors_hosts = [h.strip() for h in env.get("PAPERLESS_CORS_ALLOWED_HOSTS", "").split(",") if h.strip()]
    if any(h == "*" or "://*" in h for h in cors_hosts):
        add("PL-006", "HIGH", "Wildcard * in PAPERLESS_CORS_ALLOWED_HOSTS exposes document API cross-origin.", "Restrict to explicit trusted origins.")
    allowed_hosts = [h.strip() for h in env.get("PAPERLESS_ALLOWED_HOSTS", "").split(",") if h.strip()]
    if "*" in allowed_hosts:
        add("PL-008", "HIGH", "PAPERLESS_ALLOWED_HOSTS contains wildcard *, permitting Host-header injection.", "List explicit hostnames in PAPERLESS_ALLOWED_HOSTS.")
    if env.get("PAPERLESS_DEBUG", "false").lower() in {"true", "1", "yes"}:
        add("PL-007", "CRITICAL", "PAPERLESS_DEBUG=true exposes Django stack traces & internal settings.", "Set PAPERLESS_DEBUG=false in production.")

    pen = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(pen[f["severity"]] for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}

def run_self_test():
    vuln = "PAPERLESS_SECRET_KEY=change-me\nPAPERLESS_URL=http://docs.local\nPAPERLESS_ADMIN_PASSWORD=admin123\nPAPERLESS_DBPASS=paperless\nPAPERLESS_CORS_ALLOWED_HOSTS=*\nPAPERLESS_DEBUG=true\n"
    hard = "PAPERLESS_SECRET_KEY=${PL_SECRET}\nPAPERLESS_URL=https://docs.example.com\nPAPERLESS_DBPASS=${PL_DBPASS}\nPAPERLESS_CORS_ALLOWED_HOSTS=https://docs.example.com\nPAPERLESS_DEBUG=false\n"
    rv, rh = audit_paperless_env(vuln), audit_paperless_env(hard)
    assert rv["finding_count"] == 6 and rv["score"] == 0, f"Vuln failed: {rv}"
    assert rh["finding_count"] == 0 and rh["score"] == 100, f"Hard failed: {rh}"
    print("[PASS] Paperless-ngx .env auditor self-test (2/2 assertions)")

def main():
    ap = argparse.ArgumentParser(description="Paperless-ngx .env Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test(); return
    if not args.file:
        ap.print_help(); sys.exit(2)
    print(json.dumps(audit_paperless_env(Path(args.file).read_text(encoding="utf-8")), indent=2))

if __name__ == "__main__":
    main()
