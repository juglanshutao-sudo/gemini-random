#!/usr/bin/env python3
"""
P06: Homebox Self-Hosted Inventory (.env) Security Auditor
Batch: 20270101-gem-74w8 (gem74w8)
"""
import argparse, json, re, sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}
WEAK_SECRETS = {"", "changeme", "secret", "homebox", "password", "123456"}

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

    if env.get("HBOX_OPTIONS_ALLOW_REGISTRATION", "true").strip().lower() in {"true", "1"}:
        add("HBOX-OPEN-REG", "HIGH", "HBOX_OPTIONS_ALLOW_REGISTRATION=true permits open public registration.",
            "Set HBOX_OPTIONS_ALLOW_REGISTRATION=false after initial user setup.")

    if env.get("HBOX_MODE", "production").strip().lower() != "production":
        add("HBOX-NON-PROD", "MEDIUM", f"HBOX_MODE='{env.get('HBOX_MODE')}' enables development diagnostics.",
            "Set HBOX_MODE=production.")

    if env.get("HBOX_LOG_LEVEL", "info").strip().lower() == "debug":
        add("HBOX-DEBUG-LOG", "LOW", "HBOX_LOG_LEVEL=debug may expose sensitive request/auth logs.",
            "Set HBOX_LOG_LEVEL=info or warn.")

    db = env.get("HBOX_DATABASE_SQL_URL", env.get("HBOX_STORAGE_CONN_STRING", "")).strip()
    if db and db.lower().startswith(("postgres://", "postgresql://")):
        try:
            du = urlparse(db)
        except ValueError:
            add("HBOX-INVALID-DB-URL", "MEDIUM", "PostgreSQL connection URL is malformed.", "Percent-encode special chars.")
            du = None
        if du is not None:
            dhost = (du.hostname or "").lower()
            is_remote = dhost not in {"", "localhost", "127.0.0.1", "::1", "postgres", "db"}
            if (du.password is None and is_remote) or (du.password is not None and (du.password.lower() in WEAK_SECRETS or len(du.password) < 12)):
                add("HBOX-WEAK-DB-PASS", "CRITICAL", "PostgreSQL URL has a missing, weak, or short password (< 12 chars).",
                    "Use a >= 16-char random database password.")
            if is_remote:
                qs = {k.lower(): [x.lower() for x in vals] for k, vals in parse_qs(du.query).items()}
                modes = qs.get("sslmode", [])
                if not modes or any(m == "disable" for m in modes) or not any(m in {"require", "verify-ca", "verify-full"} for m in modes):
                    add("HBOX-DB-NO-SSL", "HIGH", f"Remote PostgreSQL host '{dhost}' disables or omits strict TLS sslmode.",
                        "Set sslmode=require or verify-full.")

    if env.get("HBOX_OIDC_ENABLED", "false").strip().lower() in {"true", "1"}:
        iss = env.get("HBOX_OIDC_ISSUER_URL", "").strip()
        if not iss:
            add("HBOX-OIDC-NO-ISSUER", "HIGH", "HBOX_OIDC_ENABLED=true without HBOX_OIDC_ISSUER_URL.",
                "Set HBOX_OIDC_ISSUER_URL to your HTTPS IdP issuer URL.")
        else:
            try:
                u = urlparse(iss)
                if u.scheme == "http" and (u.hostname or "").lower() not in LOOPBACK:
                    add("HBOX-OIDC-HTTP", "HIGH", f"HBOX_OIDC_ISSUER_URL uses plaintext HTTP ('{iss}').",
                        "Use HTTPS for OIDC issuer URL.")
            except ValueError:
                add("HBOX-OIDC-HTTP", "HIGH", "HBOX_OIDC_ISSUER_URL is malformed.", "Use valid HTTPS URL.")
        cs = env.get("HBOX_OIDC_CLIENT_SECRET", "").strip()
        if cs.lower() in WEAK_SECRETS or len(cs) < 16:
            add("HBOX-OIDC-WEAK-SECRET", "CRITICAL", "HBOX_OIDC_CLIENT_SECRET is missing, default, or < 16 chars.",
                "Rotate OIDC client secret to a >= 32-char random value.")

    if env.get("HBOX_WEB_MAX_UPLOAD_SIZE", "10").strip().isdigit() and int(env.get("HBOX_WEB_MAX_UPLOAD_SIZE", "10")) > 100:
        add("HBOX-LARGE-UPLOAD", "MEDIUM", "HBOX_WEB_MAX_UPLOAD_SIZE exceeds 100 MB (DoS risk).",
            "Keep upload limit <= 50 MB.")

    return findings

def self_test() -> int:
    insecure = """
HBOX_OPTIONS_ALLOW_REGISTRATION=true
HBOX_MODE=development
HBOX_LOG_LEVEL=debug
HBOX_DATABASE_SQL_URL="postgresql://hbox:password@db.remote.example.com:5432/homebox?sslmode=disable" # inline
HBOX_OIDC_ENABLED=true
HBOX_OIDC_ISSUER_URL=http://idp.example.com
HBOX_OIDC_CLIENT_SECRET=changeme
HBOX_WEB_MAX_UPLOAD_SIZE=500
"""
    hardened = """
HBOX_OPTIONS_ALLOW_REGISTRATION=false
HBOX_MODE=production
HBOX_LOG_LEVEL=info
HBOX_DATABASE_SQL_URL=postgresql://hbox:K9xR4mQ7vL2pZ8wN@db.remote.example.com:5432/homebox?sslmode=require
HBOX_OIDC_ENABLED=true
HBOX_OIDC_ISSUER_URL=https://idp.example.com
HBOX_OIDC_CLIENT_SECRET=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d
HBOX_WEB_MAX_UPLOAD_SIZE=25
"""
    f_bad = audit_env(parse_env(insecure))
    f_good = audit_env(parse_env(hardened))
    assert len(f_bad) == 8, f"Expected 8, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"HOMEBOX SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0

def main():
    ap = argparse.ArgumentParser(description="Homebox .env Security Auditor")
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
