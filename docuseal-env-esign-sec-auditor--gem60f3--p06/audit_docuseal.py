#!/usr/bin/env python3
"""
P06: DocuSeal Self-Hosted Electronic Signature (.env) Security Auditor
Batch: 20261231-gem-60f3 (gem60f3) — V3 Hardened
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}
WEAK_SECRETS = {"", "changeme", "secret", "docuseal", "password", "123456"}
TRUE_STRS = {"true", "1", "yes", "on"}
FALSE_STRS = {"false", "0", "no", "off"}
STRICT_SSLMODES = {"require", "verify-ca", "verify-full"}


def _parse_bool(val, default: bool = False) -> bool:
    if val is None:
        return default
    s = str(val).strip().lower()
    if s in TRUE_STRS:
        return True
    if s in FALSE_STRS:
        return False
    return default


def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        line = re.sub(r"^export\s+", "", line)
        k, v = line.split("=", 1)
        k, v = k.strip().upper(), v.strip()
        if v and v[0] in ("'", '"'):
            q = v[0]
            i, out = 1, []
            while i < len(v):
                if q == '"' and v[i] == "\\" and i + 1 < len(v):
                    out.append(v[i + 1])
                    i += 2
                    continue
                if v[i] == q:
                    break
                out.append(v[i])
                i += 1
            v = "".join(out)
        elif " #" in v:
            v = v.split(" #", 1)[0].strip()
        env[k] = v
    return env


def audit_env(env: dict) -> list:
    norm = {str(k).upper(): v for k, v in env.items()}
    findings = []

    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    sk = norm.get("SECRET_KEY_BASE", "")
    if sk.lower() in WEAK_SECRETS or len(sk) < 64 or len(set(sk)) < 10:
        add("DS-WEAK-SECRET-KEY-BASE", "CRITICAL",
            f"SECRET_KEY_BASE is missing, weak, low-entropy, or < 64 hex chars (len={len(sk)}, uniq={len(set(sk))}).",
            "Generate with `openssl rand -hex 64`.")

    if not _parse_bool(norm.get("FORCE_SSL"), default=True):
        add("DS-NO-FORCE-SSL", "HIGH", "FORCE_SSL=false permits plaintext HTTP access and non-Secure session cookies.",
            "Set FORCE_SSL=true behind HTTPS.")

    host = norm.get("HOST", "").strip()
    if host.lower().startswith("http://"):
        try:
            u = urlparse(host)
            if (u.hostname or "").lower() not in LOOPBACK:
                add("DS-HTTP-HOST", "HIGH", f"HOST uses plaintext HTTP ('{host}').",
                    "Use HTTPS or bare hostname with FORCE_SSL=true.")
        except ValueError:
            pass

    db = norm.get("DATABASE_URL", "")
    if db:
        try:
            du = urlparse(db)
            dhost = (du.hostname or "").lower()
            if du.password and (du.password.lower() in WEAK_SECRETS or len(du.password) < 12):
                add("DS-WEAK-DB-PASS", "CRITICAL", "DATABASE_URL contains a weak/short password (< 12 chars).",
                    "Use a >= 16-char random database password.")
            if dhost not in {"", "localhost", "127.0.0.1", "::1", "postgres", "db"}:
                qs = {k.lower(): [v.lower() for v in vals] for k, vals in parse_qs(du.query).items()}
                modes = set(qs.get("sslmode", []))
                if "disable" in modes or not (modes & STRICT_SSLMODES):
                    add("DS-DB-NO-SSL", "HIGH", f"Remote DATABASE_URL host '{dhost}' disables or omits strict TLS sslmode.",
                        "Enforce sslmode=require or verify-full.")
        except ValueError:
            add("DS-INVALID-DB-URL", "MEDIUM", "DATABASE_URL could not be parsed.", "Percent-encode special characters.")

    if _parse_bool(norm.get("MULTITENANT"), default=False) and _parse_bool(norm.get("ALLOW_SIGNUP"), default=True):
        add("DS-OPEN-MULTITENANT", "HIGH", "MULTITENANT=true with open signup permits arbitrary tenant creation.",
            "Disable public signup or isolate multi-tenant deployments.")

    if norm.get("RAILS_ENV", "production").lower() != "production":
        add("DS-NON-PROD-RAILS", "HIGH", f"RAILS_ENV='{norm.get('RAILS_ENV')}' exposes Rails error/debug consoles.",
            "Set RAILS_ENV=production.")

    return findings


def self_test() -> int:
    bad = """
secret_key_base=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
FORCE_SSL=no
HOST="HTTP://sign.example.com" # inline
DATABASE_URL=postgresql://docuseal:password@db.remote.example.com/docuseal?sslmode=disable
MULTITENANT=yes
ALLOW_SIGNUP=on
RAILS_ENV=development
"""
    good = """
SECRET_KEY_BASE=0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
FORCE_SSL=true
HOST=sign.example.com
DATABASE_URL='postgresql://docuseal:K9xR4mQ7vL2pZ8wN@db.remote.example.com/docuseal?sslmode=verify-full'
MULTITENANT=false
RAILS_ENV=production
"""
    fb, fg = audit_env(parse_env(bad)), audit_env(parse_env(good))
    assert len(fb) == 7, f"Expected 7, got {len(fb)}: {[x['id'] for x in fb]}"
    assert len(fg) == 0, f"Expected 0, got {len(fg)}: {[x['id'] for x in fg]}"
    print(f"DOCUSEAL SELF-TEST PASS: insecure={len(fb)}, hardened={len(fg)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="DocuSeal .env Security Auditor")
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if not args.env_file:
        ap.error("Provide .env path or --self-test")
    try:
        text = Path(args.env_file).read_text(encoding="utf-8")
        findings = audit_env(parse_env(text))
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)


if __name__ == "__main__":
    main()
