#!/usr/bin/env python3
"""
P10: Passbolt Self-Hosted Team Password Manager (.env) Security Auditor
Batch: 20261231-gem-71t5 (gem71t5)
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}
WEAK_SECRETS = {"", "changeme", "secret", "passbolt", "password", "123456"}
TRUE_VALS = {"true", "1", "yes", "on"}
FALSE_VALS = {"false", "0", "no", "off"}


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
            i, out = 1, []
            while i < len(v):
                if v[i] == "\\" and i + 1 < len(v):
                    out.append(v[i + 1]); i += 2; continue
                if v[i] == q:
                    break
                out.append(v[i]); i += 1
            v = "".join(out)
        elif " #" in v:
            v = v.split(" #", 1)[0].strip()
        env[k] = v
    return env


def audit_env(env: dict) -> list:
    findings = []

    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # 1. Missing or plaintext HTTP APP_FULL_BASE_URL
    url = env.get("APP_FULL_BASE_URL", "").strip()
    if not url:
        add("PB-MISSING-BASEURL", "HIGH", "APP_FULL_BASE_URL is missing.",
            "Set APP_FULL_BASE_URL=https://vault.example.com.")
    else:
        try:
            u = urlparse(url)
            if u.scheme == "http" and (u.hostname or "").lower() not in LOOPBACK:
                add("PB-HTTP-BASEURL", "CRITICAL", f"APP_FULL_BASE_URL uses plaintext HTTP ('{url}').",
                    "Serve Passbolt exclusively over HTTPS and set APP_FULL_BASE_URL=https://...")
        except ValueError:
            add("PB-INVALID-BASEURL", "HIGH", "APP_FULL_BASE_URL is malformed.", "Fix APP_FULL_BASE_URL.")

    # 2. SSL force disabled
    if env.get("PASSBOLT_SSL_FORCE", "true").strip().lower() in FALSE_VALS:
        add("PB-SSL-FORCE-OFF", "HIGH", "PASSBOLT_SSL_FORCE=false permits downgrade to unencrypted HTTP.",
            "Set PASSBOLT_SSL_FORCE=true.")

    # 3. Weak database password
    db_pw = env.get("DATASOURCES_DEFAULT_PASSWORD", "").strip()
    if db_pw.lower() in WEAK_SECRETS or len(db_pw) < 12:
        add("PB-WEAK-DB-PASS", "CRITICAL", "DATASOURCES_DEFAULT_PASSWORD is missing, weak, or < 12 chars.",
            "Use a >= 16-char random database password.")

    # 4. Public self-registration enabled
    if env.get("PASSBOLT_REGISTRATION_PUBLIC", "false").strip().lower() in TRUE_VALS:
        add("PB-PUBLIC-REG", "HIGH", "PASSBOLT_REGISTRATION_PUBLIC=true permits uninvited public registration.",
            "Set PASSBOLT_REGISTRATION_PUBLIC=false.")

    # 5. Missing GPG server key fingerprint
    fp = re.sub(r"\s+", "", env.get("PASSBOLT_GPG_SERVER_KEY_FINGERPRINT", ""))
    if len(fp) < 40 or not re.fullmatch(r"[0-9A-Fa-f]{40}", fp):
        add("PB-BAD-GPG-FP", "HIGH", "PASSBOLT_GPG_SERVER_KEY_FINGERPRINT is missing or not a valid 40-hex OpenPGP v4 fingerprint.",
            "Set PASSBOLT_GPG_SERVER_KEY_FINGERPRINT to your server OpenPGP key's 40-char hex fingerprint.")

    # 6. CakePHP DEBUG enabled
    if env.get("DEBUG", "false").strip().lower() in TRUE_VALS:
        add("PB-DEBUG-ON", "HIGH", "DEBUG=true exposes CakePHP stack traces and environment diagnostics.",
            "Set DEBUG=false in production.")

    # 7. SMTP TLS disabled when SMTP host is configured
    if env.get("EMAIL_TRANSPORT_DEFAULT_HOST") and env.get("EMAIL_TRANSPORT_DEFAULT_TLS", "true").strip().lower() in FALSE_VALS:
        add("PB-SMTP-NO-TLS", "MEDIUM", "EMAIL_TRANSPORT_DEFAULT_TLS=false sends account recovery emails without TLS.",
            "Set EMAIL_TRANSPORT_DEFAULT_TLS=true.")

    return findings


def self_test() -> int:
    insecure = '''
APP_FULL_BASE_URL="http://vault.example.com" # inline
PASSBOLT_SSL_FORCE=false
DATASOURCES_DEFAULT_PASSWORD=passbolt
PASSBOLT_REGISTRATION_PUBLIC=true
PASSBOLT_GPG_SERVER_KEY_FINGERPRINT=short
DEBUG=true
EMAIL_TRANSPORT_DEFAULT_HOST=smtp.example.com
EMAIL_TRANSPORT_DEFAULT_TLS=false
'''
    hardened = '''
APP_FULL_BASE_URL=https://vault.example.com
PASSBOLT_SSL_FORCE=true
DATASOURCES_DEFAULT_PASSWORD=K9xR4mQ7vL2pZ8wN5yB3
PASSBOLT_REGISTRATION_PUBLIC=false
PASSBOLT_GPG_SERVER_KEY_FINGERPRINT=0123456789ABCDEF0123456789ABCDEF01234567
DEBUG=false
EMAIL_TRANSPORT_DEFAULT_HOST=smtp.example.com
EMAIL_TRANSPORT_DEFAULT_TLS=true
'''
    f_bad = audit_env(parse_env(insecure))
    f_good = audit_env(parse_env(hardened))
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"PASSBOLT SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Passbolt .env Security Auditor")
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
