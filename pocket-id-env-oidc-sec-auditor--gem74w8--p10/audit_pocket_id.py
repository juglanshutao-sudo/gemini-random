#!/usr/bin/env python3
"""
P10: Pocket ID Self-Hosted Passkey OIDC Provider (.env) Security Auditor
Batch: 20270101-gem-74w8 (gem74w8)
"""
import argparse, json, re, sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}
WEAK_SECRETS = {"", "changeme", "secret", "pocket-id", "password", "123456"}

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
            end = v.find("'", 1)
            v = v[1:end] if end != -1 else v[1:]
        elif v and v[0] == '"':
            i, out = 1, []
            escapes = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}
            while i < len(v):
                if v[i] == "\\" and i + 1 < len(v):
                    out.append(escapes.get(v[i + 1], v[i + 1]))
                    i += 2
                    continue
                if v[i] == '"':
                    break
                out.append(v[i])
                i += 1
            v = "".join(out)
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        env[k] = v
    return env


def audit_env(env: dict) -> list:
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    app_url = env.get("PUBLIC_APP_URL", env.get("APP_URL", "")).strip()
    if app_url:
        try:
            u = urlparse(app_url)
            if u.scheme == "http" and (u.hostname or "").lower() not in LOOPBACK:
                add("PID-HTTP-APP-URL", "CRITICAL", f"PUBLIC_APP_URL uses plaintext HTTP ('{app_url}'); WebAuthn/Passkeys require HTTPS.",
                    "Serve Pocket ID behind HTTPS and set PUBLIC_APP_URL=https://...")
        except ValueError:
            add("PID-HTTP-APP-URL", "HIGH", "PUBLIC_APP_URL is malformed.", "Provide a valid HTTPS URL.")

    enc_key = env.get("ENCRYPTION_KEY", "").strip()
    if enc_key.lower() in WEAK_SECRETS or len(enc_key) < 32:
        add("PID-WEAK-ENC-KEY", "CRITICAL", f"ENCRYPTION_KEY is missing, weak, or < 32 chars (len={len(enc_key)}).",
            "Generate a >= 32-byte random key via `openssl rand -base64 32`.")

    if env.get("TRUST_PROXY", "false").strip().lower() in {"true", "1", "*"}:
        add("PID-TRUST-PROXY-ALL", "HIGH", "TRUST_PROXY=true trusts X-Forwarded-For headers from arbitrary clients.",
            "Restrict trusted proxy hops or ensure Pocket ID is only reachable from your reverse proxy.")

    if env.get("ALLOW_USER_SIGNUPS", "disabled").strip().lower() == "open":
        add("PID-OPEN-SIGNUP", "HIGH", "ALLOW_USER_SIGNUPS=open allows unauthenticated users to register OIDC accounts.",
            "Set ALLOW_USER_SIGNUPS=disabled or withToken.")

    db = env.get("DB_CONNECTION_STRING", "").strip()
    if db and db.lower().startswith(("postgres://", "postgresql://")):
        try:
            du = urlparse(db)
        except ValueError:
            add("PID-INVALID-DB-URL", "MEDIUM", "DB_CONNECTION_STRING is malformed.", "Check URL encoding.")
            du = None
        if du is not None:
            dhost = (du.hostname or "").lower()
            is_remote = dhost not in {"", "localhost", "127.0.0.1", "::1", "postgres", "db"}
            if (du.password is None and is_remote) or (du.password is not None and (du.password.lower() in WEAK_SECRETS or len(du.password) < 12)):
                add("PID-WEAK-DB-PASS", "CRITICAL", "DB_CONNECTION_STRING has a missing, weak, or short password (< 12 chars).",
                    "Use a >= 16-char random PostgreSQL password.")
            if is_remote:
                qs = {k.lower(): [x.lower() for x in vals] for k, vals in parse_qs(du.query).items()}
                modes = qs.get("sslmode", [])
                if not modes or any(m == "disable" for m in modes) or not any(m in {"require", "verify-ca", "verify-full"} for m in modes):
                    add("PID-DB-NO-SSL", "HIGH", f"Remote PostgreSQL host '{dhost}' disables or omits strict TLS sslmode.",
                        "Set sslmode=require or verify-full.")

    if env.get("LOG_LEVEL", "info").strip().lower() == "debug":
        add("PID-DEBUG-LOG", "LOW", "LOG_LEVEL=debug may log sensitive OIDC token/session details.",
            "Set LOG_LEVEL=info or warn in production.")

    return findings

def self_test() -> int:
    insecure = """
PUBLIC_APP_URL="http://id.example.com" # plaintext
ENCRYPTION_KEY=changeme
TRUST_PROXY=true
ALLOW_USER_SIGNUPS=open
DB_CONNECTION_STRING=postgresql://pocket:password@db.remote.example.com:5432/pocketid?sslmode=disable
LOG_LEVEL=debug
"""
    hardened = """
PUBLIC_APP_URL=https://id.example.com
ENCRYPTION_KEY=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b
TRUST_PROXY=false
ALLOW_USER_SIGNUPS=disabled
DB_CONNECTION_STRING=postgresql://pocket:K9xR4mQ7vL2pZ8wN@db.remote.example.com:5432/pocketid?sslmode=require
LOG_LEVEL=info
"""
    f_bad = audit_env(parse_env(insecure))
    f_good = audit_env(parse_env(hardened))
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"POCKET-ID SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0

def main():
    ap = argparse.ArgumentParser(description="Pocket ID .env Security Auditor")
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
    if args.json: print(json.dumps(findings, indent=2))
    else:
        for f in findings: print(f"[{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)

if __name__ == "__main__":
    main()
