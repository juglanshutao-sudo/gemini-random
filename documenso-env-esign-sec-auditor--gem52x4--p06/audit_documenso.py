#!/usr/bin/env python3
"""Documenso self-hosted e-signature .env security auditor (CLI + JSON + --self-test)."""
import argparse, json, re
from urllib.parse import urlparse, parse_qs, unquote

WEAK = {"", "secret", "changeme", "documenso", "password", "test", "dev", "default", "123456"}

def parse_env(text):
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = re.sub(r"^export\s+", "", k.strip())
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        else:
            v = re.sub(r"\s+#.*$", "", v).strip()
        env[k] = v
    return env

def weak_secret(v, n=32):
    s = v.strip()
    return s.lower() in WEAK or len(s) < n or len(set(s)) < 8

def audit_env(env):
    findings = []
    def add(rid, sev, key, msg):
        findings.append({"id": rid, "severity": sev, "key": key, "message": msg})

    # DOCM-001: NEXTAUTH_SECRET
    if weak_secret(env.get("NEXTAUTH_SECRET", ""), 32):
        add("DOCM-001", "CRITICAL", "NEXTAUTH_SECRET", "NEXTAUTH_SECRET missing or < 32 chars (JWT/session forgery risk)")

    # DOCM-002: NEXT_PRIVATE_ENCRYPTION_KEY
    k1 = env.get("NEXT_PRIVATE_ENCRYPTION_KEY", "")
    if weak_secret(k1, 32):
        add("DOCM-002", "CRITICAL", "NEXT_PRIVATE_ENCRYPTION_KEY", "Primary encryption key missing or weak (< 32 chars)")

    # DOCM-003: NEXT_PRIVATE_ENCRYPTION_SECONDARY_KEY distinct & strong
    k2 = env.get("NEXT_PRIVATE_ENCRYPTION_SECONDARY_KEY", "")
    if weak_secret(k2, 32) or (k1 and k1 == k2):
        add("DOCM-003", "CRITICAL", "NEXT_PRIVATE_ENCRYPTION_SECONDARY_KEY", "Secondary encryption key missing, weak, or identical to primary key")

    # DOCM-004: NEXT_PRIVATE_SIGNING_PASSPHRASE (PDF signing cert)
    if weak_secret(env.get("NEXT_PRIVATE_SIGNING_PASSPHRASE", ""), 16):
        add("DOCM-004", "CRITICAL", "NEXT_PRIVATE_SIGNING_PASSPHRASE", "PDF P12 signing certificate passphrase missing or < 16 chars")

    # DOCM-005: NEXT_PRIVATE_DATABASE_URL sslmode & password
    dbu = env.get("NEXT_PRIVATE_DATABASE_URL", "").strip()
    pu = urlparse(dbu)
    qs = parse_qs(pu.query)
    sslmode = (qs.get("sslmode", [""])[-1]).lower()
    db_pw = unquote(pu.password or "")
    if not dbu or pu.scheme.lower() not in ("postgres", "postgresql") or sslmode not in ("require", "verify-ca", "verify-full") or weak_secret(db_pw, 12):
        add("DOCM-005", "HIGH", "NEXT_PRIVATE_DATABASE_URL", "Database URL missing strong password or sslmode=require|verify-ca|verify-full")

    # DOCM-006: NEXT_PUBLIC_WEBAPP_URL HTTPS
    web = env.get("NEXT_PUBLIC_WEBAPP_URL", "").strip()
    pw = urlparse(web)
    if pw.scheme.lower() != "https" or not pw.hostname or pw.username or pw.password:
        add("DOCM-006", "HIGH", "NEXT_PUBLIC_WEBAPP_URL", f"NEXT_PUBLIC_WEBAPP_URL='{web or 'unset'}' must use https://")

    # DOCM-007: NEXT_PUBLIC_DISABLE_SIGNUP
    if env.get("NEXT_PUBLIC_DISABLE_SIGNUP", "").strip().lower() not in ("true", "1", "yes"):
        add("DOCM-007", "HIGH", "NEXT_PUBLIC_DISABLE_SIGNUP", "Open user registration is not disabled (NEXT_PUBLIC_DISABLE_SIGNUP!=true)")

    # DOCM-008: NEXT_PRIVATE_SMTP_SECURE
    if env.get("NEXT_PRIVATE_SMTP_HOST", "").strip() and env.get("NEXT_PRIVATE_SMTP_SECURE", "").strip().lower() not in ("true", "1", "yes"):
        add("DOCM-008", "MEDIUM", "NEXT_PRIVATE_SMTP_SECURE", "SMTP configured without NEXT_PRIVATE_SMTP_SECURE=true")

    # DOCM-009: NEXT_PUBLIC_UPLOAD_TRANSPORT S3 endpoint HTTPS
    s3 = env.get("NEXT_PRIVATE_UPLOAD_ENDPOINT", "").strip()
    if env.get("NEXT_PUBLIC_UPLOAD_TRANSPORT", "").strip().lower() == "s3" and s3 and not s3.lower().startswith("https://"):
        add("DOCM-009", "HIGH", "NEXT_PRIVATE_UPLOAD_ENDPOINT", "S3 document storage transport requires an https:// endpoint")

    return findings

def self_test():
    insecure = parse_env("""
NEXTAUTH_SECRET=documenso
NEXT_PRIVATE_ENCRYPTION_KEY=shortkey
NEXT_PRIVATE_ENCRYPTION_SECONDARY_KEY=shortkey
NEXT_PRIVATE_SIGNING_PASSPHRASE=123456
NEXT_PRIVATE_DATABASE_URL=postgresql://doc:pass@db:5432/doc?sslmode=prefer
NEXT_PUBLIC_WEBAPP_URL=http://sign.example.com
NEXT_PUBLIC_DISABLE_SIGNUP=false
NEXT_PRIVATE_SMTP_HOST=smtp.example.com
NEXT_PRIVATE_SMTP_SECURE=false
NEXT_PUBLIC_UPLOAD_TRANSPORT=s3
NEXT_PRIVATE_UPLOAD_ENDPOINT=http://minio.local:9000
""")
    hardened = parse_env("""
NEXTAUTH_SECRET=a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90
NEXT_PRIVATE_ENCRYPTION_KEY=7f6e5d4c3b2a190817263544536271809f8e7d6c5b4a39281726354453627180
NEXT_PRIVATE_ENCRYPTION_SECONDARY_KEY=1029384756afbecd0192837465fedcba09182736455463728190a1b2c3d4e5f6
NEXT_PRIVATE_SIGNING_PASSPHRASE=SignCert#9xQ4!mW7^kL2$vP8
NEXT_PRIVATE_DATABASE_URL=postgresql://doc:DbPass%239xQ4!mW7@db.internal:5432/doc?sslmode=verify-full
NEXT_PUBLIC_WEBAPP_URL=https://sign.example.com
NEXT_PUBLIC_DISABLE_SIGNUP=true
NEXT_PRIVATE_SMTP_HOST=smtp.example.com
NEXT_PRIVATE_SMTP_SECURE=true
NEXT_PUBLIC_UPLOAD_TRANSPORT=s3
NEXT_PRIVATE_UPLOAD_ENDPOINT=https://s3.example.com
""")
    fi, fh = audit_env(insecure), audit_env(hardened)
    assert len(fi) == 9, f"Expected 9 insecure findings, got {len(fi)}: {fi}"
    assert len(fh) == 0, f"Expected 0 hardened findings, got {len(fh)}: {fh}"
    print(f"DOCUMENSO_SELF_TEST PASS: insecure={len(fi)} hardened={len(fh)}")

def main():
    ap = argparse.ArgumentParser(description="Documenso .env security auditor")
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.env_file:
        ap.error("Provide an .env file or --self-test")
    with open(args.env_file, "r", encoding="utf-8") as f:
        res = audit_env(parse_env(f.read()))
    if args.json:
        print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    else:
        for item in res:
            print(f"[{item['severity']}] {item['id']} ({item['key']}): {item['message']}")
        print(f"Total findings: {len(res)}")

if __name__ == "__main__":
    main()
