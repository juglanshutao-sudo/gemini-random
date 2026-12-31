#!/usr/bin/env python3
"""
P06: Standard Notes Self-Hosted Syncing Server (.env) Security Auditor
Batch: 20270101-gem-80c5 (gem80c5)
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}
WEAK_SECRETS = {"", "changeme", "secret", "standardnotes", "password", "123456", "your-secret-here"}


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

    jwt_sec = env.get("AUTH_JWT_SECRET", "")
    if jwt_sec.lower() in WEAK_SECRETS or len(jwt_sec) < 32:
        add("SN-WEAK-JWT-SECRET", "CRITICAL", f"AUTH_JWT_SECRET is missing, weak, or < 32 chars (len={len(jwt_sec)}).",
            "Generate a >= 64-char hex secret via `openssl rand -hex 32`.")

    enc_key = env.get("AUTH_SERVER_ENCRYPTION_SERVER_KEY", "")
    if enc_key.lower() in WEAK_SECRETS or len(enc_key) < 64 or len(enc_key) % 2 != 0 or not re.fullmatch(r"[0-9a-fA-F]{64,}", enc_key):
        add("SN-WEAK-ENC-KEY", "CRITICAL", "AUTH_SERVER_ENCRYPTION_SERVER_KEY must be a >= 64-char random hex key (32 bytes).",
            "Generate via `openssl rand -hex 32`.")

    valet = env.get("VALET_TOKEN_SECRET", "")
    if valet.lower() in WEAK_SECRETS or len(valet) < 32:
        add("SN-WEAK-VALET-SECRET", "HIGH", f"VALET_TOKEN_SECRET is missing, weak, or < 32 chars (len={len(valet)}).",
            "Generate a >= 64-char hex secret for VALET_TOKEN_SECRET.")

    if env.get("DISABLE_USER_REGISTRATION", "false").lower() not in {"true", "1"}:
        add("SN-OPEN-REGISTRATION", "HIGH", "DISABLE_USER_REGISTRATION is not 'true', permitting open public signups.",
            "Set DISABLE_USER_REGISTRATION=true on personal/private Standard Notes instances.")

    db_pw = env.get("DB_PASSWORD", "")
    if db_pw.lower() in WEAK_SECRETS or len(db_pw) < 12:
        add("SN-WEAK-DB-PASS", "CRITICAL", "DB_PASSWORD is missing, weak, or < 12 chars.",
            "Use a >= 16-char random MySQL/MariaDB password.")

    pub_url = env.get("PUBLIC_FILES_SERVER_URL") or env.get("PUBLIC_URL", "")
    if pub_url:
        try:
            u = urlparse(pub_url)
            if u.scheme == "http" and (u.hostname or "").lower() not in LOOPBACK:
                add("SN-HTTP-PUBLIC-URL", "HIGH", f"Public URL uses plaintext HTTP ('{pub_url}').",
                    "Serve Standard Notes behind HTTPS and update URL to https://...")
        except ValueError:
            add("SN-HTTP-PUBLIC-URL", "MEDIUM", f"Malformed public URL '{pub_url}'.", "Provide a valid HTTPS URL.")

    if env.get("LOG_LEVEL", "info").lower() in {"debug", "trace", "silly"}:
        add("SN-DEBUG-LOG", "LOW", f"LOG_LEVEL={env.get('LOG_LEVEL')} may leak sensitive request/token metadata.",
            "Use LOG_LEVEL=info or warn in production.")

    return findings


def self_test() -> int:
    insecure = """
AUTH_JWT_SECRET=changeme
AUTH_SERVER_ENCRYPTION_SERVER_KEY=nothex123
VALET_TOKEN_SECRET=short
DISABLE_USER_REGISTRATION=false
DB_PASSWORD=standardnotes
PUBLIC_FILES_SERVER_URL="http://notes.example.com/files" # inline
LOG_LEVEL=debug
"""
    hardened = """
AUTH_JWT_SECRET=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d7e6f5a4b3c2d1e0f9a8b
AUTH_SERVER_ENCRYPTION_SERVER_KEY=0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
VALET_TOKEN_SECRET=f1e2d3c4b5a69788796a5b4c3d2e1f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e
DISABLE_USER_REGISTRATION=true
DB_PASSWORD=K9xR4mQ7vL2pZ8wN5yB3
PUBLIC_FILES_SERVER_URL=https://notes.example.com/files
LOG_LEVEL=info
"""
    f_bad = audit_env(parse_env(insecure))
    f_good = audit_env(parse_env(hardened))
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"STANDARDNOTES SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Standard Notes .env Security Auditor")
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
