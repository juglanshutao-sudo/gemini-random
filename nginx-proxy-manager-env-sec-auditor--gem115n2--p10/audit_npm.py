#!/usr/bin/env python3
"""Nginx Proxy Manager .env / config.json Offline Security Auditor (10 Deterministic Rules)."""
import argparse, json, re

def parse_env_text(text):
    env = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.strip()
        if v and v[0] in ('"', "'") and v[-1] == v[0] and len(v) >= 2:
            v = v[1:-1]
        else:
            # Strip unquoted inline comments preceded by whitespace
            v = re.sub(r"\s+#.*$", "", v).strip().strip('"').strip("'")
        env[k.strip()] = v
    return env

def audit_npm(env):
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # NPM-01: Default admin credentials or short password
    admin_email = env.get("INITIAL_ADMIN_EMAIL", "")
    admin_pw = env.get("INITIAL_ADMIN_PASSWORD", "")
    if admin_email in ("admin@example.com", "") or admin_pw in ("changeme", "admin", "password", "123456") or (admin_pw and len(admin_pw) < 12):
        add("NPM-01", "CRITICAL", "Default INITIAL_ADMIN_EMAIL or weak/short INITIAL_ADMIN_PASSWORD (<12 chars) detected.", "Set strong unique admin email and 16+ char password.")

    # NPM-02: Weak or empty DB password when external DB is configured
    db_user = (env.get("DB_MYSQL_USER") or env.get("DB_POSTGRES_USER") or "").lower()
    db_pw = env.get("DB_MYSQL_PASSWORD") if "DB_MYSQL_PASSWORD" in env else (env.get("DB_POSTGRES_PASSWORD") if "DB_POSTGRES_PASSWORD" in env else "")
    if db_pw in ("npm", "password", "root", "changeme") or (db_pw and len(db_pw) < 12) or (db_user and not db_pw):
        add("NPM-02", "CRITICAL", "Database password is missing, default ('npm'), or shorter than 12 characters.", "Rotate DB password to a 16+ character random secret.")

    # NPM-03: Root database user
    if db_user in ("root", "postgres", "admin"):
        add("NPM-03", "HIGH", f"Database uses superuser account '{db_user}'.", "Create a least-privilege dedicated DB user for NPM.")

    # NPM-04: Admin UI port 81 bound publicly (IPv4 or IPv6 wildcard)
    admin_bind = str(env.get("ADMIN_BIND_ADDR", "0.0.0.0:81")).strip()
    if admin_bind.startswith("0.0.0.0") or admin_bind.startswith("[::]:") or admin_bind.startswith(":") or admin_bind == "::":
        add("NPM-04", "HIGH", f"Admin UI (port 81) bound to public wildcard ({admin_bind}).", "Bind port 81 to 127.0.0.1 or internal management VLAN/VPN.")

    # NPM-05: Debug mode enabled
    if str(env.get("DEBUG", "false")).lower() in ("true", "1", "yes"):
        add("NPM-05", "MEDIUM", "DEBUG mode is enabled.", "Set DEBUG=false in production.")

    # NPM-06: X-Forwarded-For trust all proxies
    if str(env.get("TRUST_ALL_PROXIES", "false")).lower() in ("true", "1"):
        add("NPM-06", "HIGH", "TRUST_ALL_PROXIES=true allows client IP spoofing.", "Restrict real_ip_from to known proxy CIDRs.")

    # NPM-07: SQLite used with world-readable path or /tmp
    sq = env.get("DB_SQLITE_FILE", "")
    if sq.startswith("/tmp/"):
        add("NPM-07", "HIGH", "DB_SQLITE_FILE stored in /tmp (volatile & world-accessible).", "Move SQLite DB to persistent restricted volume /data/database.sqlite.")

    # NPM-08: Missing, weak, or short JWT secret
    jwt_sec = env.get("JWT_SECRET", "")
    if not jwt_sec or len(jwt_sec) < 32 or jwt_sec.lower() in ("changeme", "secret", "npm-secret"):
        add("NPM-08", "CRITICAL", "JWT_SECRET is missing, weak, or shorter than 32 chars.", "Generate a 32+ byte random JWT secret.")

    # NPM-09: TLS verification disabled for ACME / upstream
    if str(env.get("NODE_TLS_REJECT_UNAUTHORIZED", "1")) == "0":
        add("NPM-09", "CRITICAL", "NODE_TLS_REJECT_UNAUTHORIZED=0 disables TLS certificate verification.", "Remove NODE_TLS_REJECT_UNAUTHORIZED=0.")

    # NPM-10: Missing Let's Encrypt contact email
    if not env.get("LETSENCRYPT_EMAIL") or env.get("LETSENCRYPT_EMAIL") == "admin@example.com":
        add("NPM-10", "LOW", "LETSENCRYPT_EMAIL is missing or placeholder.", "Provide a real ops email for certificate expiry notices.")

    score = max(0, 100 - sum({"CRITICAL":25, "HIGH":15, "MEDIUM":8, "LOW":4}[f["severity"]] for f in findings))
    return {"score": score, "count": len(findings), "findings": findings}

def self_test():
    bad_env = parse_env_text("""
INITIAL_ADMIN_EMAIL=admin@example.com # default
INITIAL_ADMIN_PASSWORD=short123
DB_MYSQL_USER=root
DB_MYSQL_PASSWORD=
ADMIN_BIND_ADDR=[::]:81
DEBUG=true # enable debug
TRUST_ALL_PROXIES=true
DB_SQLITE_FILE=/tmp/db.sqlite
NODE_TLS_REJECT_UNAUTHORIZED=0
LETSENCRYPT_EMAIL=admin@example.com
""")
    r_bad = audit_npm(bad_env)
    assert r_bad["count"] == 10 and r_bad["score"] == 0, f"Expected 10 findings, got {r_bad}"
    good_env = parse_env_text("""
INITIAL_ADMIN_EMAIL=ops@acme.example # ops team
INITIAL_ADMIN_PASSWORD=S3cur3!Passw0rd#2027
DB_MYSQL_USER=npm_svc
DB_MYSQL_PASSWORD=9f8e7d6c5b4a39281706
ADMIN_BIND_ADDR=127.0.0.1:81
DEBUG=false # prod
TRUST_ALL_PROXIES=false
DB_SQLITE_FILE=/data/database.sqlite
JWT_SECRET=0123456789abcdef0123456789abcdef0123456789abcdef
NODE_TLS_REJECT_UNAUTHORIZED=1
LETSENCRYPT_EMAIL=certs@acme.example
""")
    r_good = audit_npm(good_env)
    assert r_good["count"] == 0 and r_good["score"] == 100, f"Expected 0 findings, got {r_good}"
    print(f"P10 NPM SELF-TEST PASS (insecure={r_bad['count']}/score={r_bad['score']}, secure={r_good['count']}/score={r_good['score']})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Nginx Proxy Manager .env/config.json Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        self_test()
    else:
        with open(args.file, "r", encoding="utf-8") as fh:
            raw = fh.read()
        data = json.loads(raw) if args.file.endswith(".json") else parse_env_text(raw)
        print(json.dumps(audit_npm(data), indent=2, ensure_ascii=False))
