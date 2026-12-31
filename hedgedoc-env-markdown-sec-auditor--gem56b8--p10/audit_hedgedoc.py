#!/usr/bin/env python3
"""
P10: HedgeDoc Self-Hosted Collaborative Markdown (.env) Security Auditor
Batch: 20261231-gem-56b8 (gem56b8)
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

WEAK_SECRETS = {"", "changeme", "secret", "hedgedoc", "codimd", "password", "123456"}


def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        line = re.sub(r"^export\s+", "", line)
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if v and v[0] in ("'", '"'):
            q = v[0]
            end_q = v.find(q, 1)
            v = v[1:end_q] if end_q != -1 else v[1:]
        elif " #" in v:
            v = v.split(" #", 1)[0].strip()
        env[k] = v
    return env


def audit_env(env: dict) -> list:
    findings = []

    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # 1. Weak or missing CMD_SESSION_SECRET
    ss = env.get("CMD_SESSION_SECRET", "")
    if ss.lower() in WEAK_SECRETS or len(ss) < 32:
        add("HD-WEAK-SESSION-SECRET", "CRITICAL", f"CMD_SESSION_SECRET is missing, weak, or < 32 chars (len={len(ss)}).",
            "Set CMD_SESSION_SECRET to a >= 32-char CSPRNG secret.")

    # 2. Anonymous note creation/editing enabled
    if env.get("CMD_ALLOW_ANONYMOUS", "true").lower() == "true":
        add("HD-ALLOW-ANON", "HIGH", "CMD_ALLOW_ANONYMOUS=true allows unauthenticated users to create/edit notes.",
            "Set CMD_ALLOW_ANONYMOUS=false on private deployments.")

    # 3. Free URL creation enabled
    if env.get("CMD_ALLOW_FREEURL", "false").lower() == "true":
        add("HD-ALLOW-FREEURL", "MEDIUM", "CMD_ALLOW_FREEURL=true lets anyone create notes at arbitrary URL paths.",
            "Set CMD_ALLOW_FREEURL=false.")

    # 4. Plaintext HTTP protocol (CMD_PROTOCOL_USESSL != true)
    if env.get("CMD_PROTOCOL_USESSL", "false").lower() != "true":
        add("HD-NO-SSL", "HIGH", "CMD_PROTOCOL_USESSL is not 'true', generating plaintext http:// links and insecure cookies.",
            "Terminate TLS and set CMD_PROTOCOL_USESSL=true.")

    # 5. Open email registration enabled
    if env.get("CMD_ALLOW_EMAIL_REGISTER", "true").lower() == "true":
        add("HD-OPEN-EMAIL-REG", "HIGH", "CMD_ALLOW_EMAIL_REGISTER=true allows open public email registration.",
            "Set CMD_ALLOW_EMAIL_REGISTER=false and rely on SSO/OIDC or admin-provisioned accounts.")

    # 6. CSP disabled
    if env.get("CMD_CSP_ENABLE", "true").lower() == "false":
        add("HD-CSP-DISABLED", "HIGH", "CMD_CSP_ENABLE=false disables Content-Security-Policy XSS mitigations.",
            "Keep CMD_CSP_ENABLE=true.")

    # 7. Weak DB password in CMD_DB_URL
    db = env.get("CMD_DB_URL", "")
    if db:
        try:
            du = urlparse(db)
        except ValueError:
            add("HD-INVALID-DB-URL", "MEDIUM", "CMD_DB_URL could not be parsed (check URL-encoding).",
                "Percent-encode special characters in CMD_DB_URL.")
            du = None
        if du is not None:
            dhost = (du.hostname or "").lower()
            if du.password and (du.password.lower() in WEAK_SECRETS or len(du.password) < 12):
                add("HD-WEAK-DB-PASS", "CRITICAL", "CMD_DB_URL contains a weak/short password (< 12 chars).",
                    "Use a >= 16-char random database password.")
            if dhost not in {"", "localhost", "127.0.0.1", "::1", "postgres", "db"} and "sslmode=disable" in db.lower():
                add("HD-DB-NO-SSL", "HIGH", f"Remote CMD_DB_URL host '{dhost}' disables SSL (sslmode=disable).",
                    "Enable sslmode=require or verify-full for external databases.")

    return findings


def self_test() -> int:
    insecure = '''
CMD_SESSION_SECRET=changeme
CMD_ALLOW_ANONYMOUS=true
CMD_ALLOW_FREEURL=true
CMD_PROTOCOL_USESSL=false
CMD_ALLOW_EMAIL_REGISTER=true
CMD_CSP_ENABLE=false
CMD_DB_URL="postgres://hedgedoc:password@db:5432/hedgedoc" # inline
'''
    hardened = '''
CMD_SESSION_SECRET=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b
CMD_ALLOW_ANONYMOUS=false
CMD_ALLOW_FREEURL=false
CMD_PROTOCOL_USESSL=true
CMD_ALLOW_EMAIL_REGISTER=false
CMD_CSP_ENABLE=true
CMD_DB_URL=postgres://hedgedoc:K9xR4mQ7vL2pZ8wN@db:5432/hedgedoc
'''
    f_bad = audit_env(parse_env(insecure))
    f_good = audit_env(parse_env(hardened))
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"HEDGEDOC SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="HedgeDoc .env Security Auditor")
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
    except Exception as exc:
        print(f"ERROR: failed to read {args.env_file}: {exc}", file=sys.stderr)
        sys.exit(2)
    findings = audit_env(parse_env(text))
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)


if __name__ == "__main__":
    main()
