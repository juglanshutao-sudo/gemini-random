#!/usr/bin/env python3
"""
P06: OpenProject Self-Hosted PM (.env) Security Auditor
Batch: 20270101-gem-87j2 (gem87j2)
"""
import argparse, json, re, sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs

WEAK_SECRETS = {"", "changeme", "secret", "openproject", "password", "123456"}

def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        line = re.sub(r"^export\s+", "", line)
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if v and v[0] == "'":
            end_q = v.find("'", 1)
            v = v[1:end_q] if end_q != -1 else v[1:]
        elif v and v[0] == '"':
            i, out = 1, []
            while i < len(v):
                if v[i] == "\\" and i + 1 < len(v):
                    out.append(v[i + 1]); i += 2; continue
                if v[i] == '"':
                    break
                out.append(v[i]); i += 1
            v = "".join(out)
        elif "#" in v:
            v = v.split("#", 1)[0].strip()
        env[k] = v
    return env


def audit_env(env: dict) -> list:
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    sk = env.get("OPENPROJECT_SECRET_KEY_BASE", env.get("SECRET_KEY_BASE", ""))
    if sk.lower() in WEAK_SECRETS or len(sk) < 32:
        add("OP-WEAK-SECRET-KEY-BASE", "CRITICAL", f"OPENPROJECT_SECRET_KEY_BASE is default or < 32 chars (len={len(sk)}).",
            "Generate a 64-byte hex key via `openssl rand -hex 64`.")

    if env.get("OPENPROJECT_HTTPS", "true").lower() in {"false", "0"}:
        add("OP-HTTPS-DISABLED", "HIGH", "OPENPROJECT_HTTPS=false disables secure cookies and HTTPS redirects.",
            "Serve OpenProject behind HTTPS and set OPENPROJECT_HTTPS=true.")

    if env.get("OPENPROJECT_HSTS", "true").lower() in {"false", "0"}:
        add("OP-HSTS-DISABLED", "MEDIUM", "OPENPROJECT_HSTS=false disables HTTP Strict-Transport-Security.",
            "Keep OPENPROJECT_HSTS=true in production.")

    db = env.get("DATABASE_URL", "")
    if db:
        try:
            du = urlparse(db)
            dhost = (du.hostname or "").lower()
            pw = du.password or ""
            if (pw.lower() in WEAK_SECRETS or len(pw) < 12):
                add("OP-WEAK-DB-PASS", "CRITICAL", "DATABASE_URL contains a missing, weak, or short (< 12 chars) password.",
                    "Rotate PostgreSQL credentials to a >= 16-char random password.")
            if dhost not in {"", "localhost", "127.0.0.1", "::1", "postgres", "db"}:
                qs = {k.lower(): [v.lower() for v in vs] for k, vs in parse_qs(du.query).items()}
                modes = qs.get("sslmode", [])
                eff_mode = modes[-1] if modes else ""
                if eff_mode not in {"require", "verify-ca", "verify-full"}:
                    add("OP-DB-NO-SSL", "HIGH", f"Remote DATABASE_URL host '{dhost}' disables or omits strict TLS sslmode.",
                        "Set sslmode=require or verify-full.")
        except ValueError:
            add("OP-INVALID-DB-URL", "MEDIUM", "DATABASE_URL could not be parsed.", "Percent-encode special characters.")

    if env.get("OPENPROJECT_SELF__REGISTRATION", "0").strip().lower() in {"3", "automatic"}:
        add("OP-AUTO-SELF-REG", "HIGH", "OPENPROJECT_SELF__REGISTRATION=3 allows instant unapproved public registration.",
            "Set OPENPROJECT_SELF__REGISTRATION=0 (disabled) or 2 (manual admin approval).")

    if env.get("RAILS_ENV", "production").lower() != "production" or env.get("OPENPROJECT_LOG__LEVEL", "info").lower() == "debug":
        add("OP-NONPROD-OR-DEBUG", "MEDIUM", "Non-production RAILS_ENV or DEBUG log level enabled.",
            "Set RAILS_ENV=production and OPENPROJECT_LOG__LEVEL=info.")
    return findings


def self_test() -> int:
    insecure = """
OPENPROJECT_SECRET_KEY_BASE=secret
OPENPROJECT_HTTPS=false
OPENPROJECT_HSTS=false
DATABASE_URL=postgres://openproject:password@db.remote.example.com:5432/openproject?sslmode=disable
OPENPROJECT_SELF__REGISTRATION=3
OPENPROJECT_LOG__LEVEL=debug
"""
    hardened = """
OPENPROJECT_SECRET_KEY_BASE=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d7e6f5a4b3c2d1e0f9a8b
OPENPROJECT_HTTPS=true
OPENPROJECT_HSTS=true
DATABASE_URL=postgres://openproject:K9xR4mQ7vL2pZ8wN@db.remote.example.com:5432/openproject?sslmode=require
OPENPROJECT_SELF__REGISTRATION=0
RAILS_ENV=production
OPENPROJECT_LOG__LEVEL=info
"""
    fb, fg = audit_env(parse_env(insecure)), audit_env(parse_env(hardened))
    assert len(fb) == 7, f"Expected 7, got {len(fb)}: {[x['id'] for x in fb]}"
    assert len(fg) == 0, f"Expected 0, got {len(fg)}: {[x['id'] for x in fg]}"
    print(f"OPENPROJECT SELF-TEST PASS: insecure={len(fb)}, hardened={len(fg)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="OpenProject .env Security Auditor")
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test: sys.exit(self_test())
    if not args.env_file: ap.error("Provide .env path or --self-test")
    try:
        text = Path(args.env_file).read_text(encoding="utf-8")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr); sys.exit(2)
    findings = audit_env(parse_env(text))
    print(json.dumps(findings, indent=2) if args.json else "\n".join(f"[{f['severity']}] {f['id']}: {f['message']}" for f in findings))
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)

if __name__ == "__main__":
    main()
