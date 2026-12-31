#!/usr/bin/env python3
"""
P05: Mealie Self-Hosted Recipe Manager (.env) Security Auditor
Batch: 20261231-gem-55a7 (gem55a7)
"""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

DEFAULT_SECRETS = {"", "changeme", "secret", "mealie", "supersecret", "my-secret-key", "password", "123456"}


def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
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

    # 1. Public signup enabled
    if env.get("ALLOW_SIGNUP", "false").lower() == "true":
        add("MEA-ALLOW-SIGNUP", "HIGH", "ALLOW_SIGNUP=true permits unauthenticated public registration.",
            "Set ALLOW_SIGNUP=false and use invitation tokens for new users.")

    # 2. HTTP BASE_URL
    base_url = env.get("BASE_URL", "")
    if base_url:
        u = urlparse(base_url)
        host = (u.hostname or "").lower()
        if u.scheme == "http" and host not in {"localhost", "127.0.0.1", "::1"}:
            add("MEA-HTTP-BASEURL", "HIGH", f"BASE_URL uses plaintext HTTP on non-loopback host '{host}'.",
                "Serve Mealie behind HTTPS and set BASE_URL=https://...")

    # 3. Weak or missing PostgreSQL password when using postgres
    db_engine = env.get("DB_ENGINE", "sqlite").lower()
    if db_engine in {"postgres", "postgresql"}:
        pg_pass = env.get("POSTGRES_PASSWORD", "")
        if pg_pass.lower() in DEFAULT_SECRETS or len(pg_pass) < 12:
            add("MEA-WEAK-PG-PASS", "CRITICAL", "POSTGRES_PASSWORD is missing, default, or < 12 characters.",
                "Use a >= 16-char random secret via Docker secrets or vault.")

    # 4. SMTP plaintext / weak auth or missing TLS
    if env.get("SMTP_HOST"):
        if env.get("SMTP_AUTH_STRATEGY", "TLS").upper() == "NONE":
            add("MEA-SMTP-NO-TLS", "MEDIUM", "SMTP_AUTH_STRATEGY=NONE transmits credentials/mail without TLS.",
                "Set SMTP_AUTH_STRATEGY=TLS or SSL.")

    # 5. OpenAI / OIDC secrets hardcoded weak or OIDC auto-redirect without signup guard
    if env.get("OIDC_AUTH_ENABLED", "false").lower() == "true":
        if env.get("OIDC_SIGNUP_ENABLED", "true").lower() == "true" and not env.get("OIDC_USER_GROUP"):
            add("MEA-OIDC-UNRESTRICTED", "HIGH", "OIDC_SIGNUP_ENABLED=true without OIDC_USER_GROUP restriction.",
                "Restrict OIDC_USER_GROUP or disable OIDC_SIGNUP_ENABLED.")

    # 6. Weak or missing API token / default password login allowed with weak JWT/secret
    if env.get("API_DOCS", "true").lower() == "true":
        add("MEA-API-DOCS-EXPOSED", "MEDIUM", "API_DOCS=true exposes interactive Swagger/OpenAPI docs in production.",
            "Set API_DOCS=false on public-facing deployments.")

    # 7. Weak or default MAX_WORKERS / insecure token time (> 720h)
    try:
        tok_hrs = int(env.get("TOKEN_TIME", "48"))
        if tok_hrs <= 0:
            add("MEA-INVALID-TOKEN-TTL", "LOW", f"TOKEN_TIME={tok_hrs}h must be positive.",
                "Set TOKEN_TIME to a positive integer (e.g., 48).")
        elif tok_hrs > 720:
            add("MEA-LONG-TOKEN-TTL", "MEDIUM", f"TOKEN_TIME={tok_hrs}h exceeds 30 days (720h).",
                "Keep TOKEN_TIME <= 168h (7 days) to limit stolen JWT blast radius.")
    except ValueError:
        add("MEA-INVALID-TOKEN-TTL", "LOW", "TOKEN_TIME is not a valid integer.", "Set TOKEN_TIME to an integer (e.g., 48).")

    # 8. LOG_LEVEL=DEBUG in production
    if env.get("LOG_LEVEL", "INFO").upper() == "DEBUG":
        add("MEA-DEBUG-LOG", "LOW", "LOG_LEVEL=DEBUG may log sensitive request/auth metadata.",
            "Use LOG_LEVEL=INFO or WARNING in production.")

    return findings


def self_test() -> int:
    insecure = """
ALLOW_SIGNUP=true
BASE_URL="http://recipes.example.com" # inline comment
DB_ENGINE=postgresql
POSTGRES_PASSWORD=mealie
SMTP_HOST=smtp.example.com
SMTP_AUTH_STRATEGY=NONE
OIDC_AUTH_ENABLED=true
OIDC_SIGNUP_ENABLED=true
API_DOCS=true
TOKEN_TIME=2000
LOG_LEVEL=DEBUG
"""
    hardened = """
ALLOW_SIGNUP=false
BASE_URL=https://recipes.example.com
DB_ENGINE=postgres
POSTGRES_PASSWORD=K9!xR4#mQ7$vL2@pZ8&wN5
SMTP_HOST=smtp.example.com
SMTP_AUTH_STRATEGY=TLS
OIDC_AUTH_ENABLED=true
OIDC_SIGNUP_ENABLED=true
OIDC_USER_GROUP=mealie-users
API_DOCS=false
TOKEN_TIME=48
LOG_LEVEL=INFO
"""
    f_bad = audit_env(parse_env(insecure))
    f_good = audit_env(parse_env(hardened))
    assert len(f_bad) == 8, f"Expected 8 findings, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0 findings, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"MEALIE SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Mealie .env Security Auditor")
    ap.add_argument("env_file", nargs="?", help="Path to Mealie .env file")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if not args.env_file:
        ap.error("Provide an .env path or --self-test")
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
