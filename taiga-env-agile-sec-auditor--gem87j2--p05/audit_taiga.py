#!/usr/bin/env python3
"""
P05: Taiga Self-Hosted Agile PM (.env) Security Auditor
Batch: 20270101-gem-87j2 (gem87j2)
"""
import argparse, json, re, sys
from pathlib import Path

WEAK_SECRETS = {"", "taiga-secret-key", "changeme", "secret", "taiga", "password", "123456"}
LOOPBACK = {"localhost", "127.0.0.1", "::1"}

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

    sk = env.get("TAIGA_SECRET_KEY", env.get("SECRET_KEY", ""))
    if sk.lower() in WEAK_SECRETS or len(sk) < 32:
        add("TGA-WEAK-SECRET", "CRITICAL", f"TAIGA_SECRET_KEY is default or < 32 chars (len={len(sk)}).",
            "Generate a >= 50-char random key for TAIGA_SECRET_KEY.")

    if env.get("PUBLIC_REGISTER_ENABLED", "False").lower() in {"true", "1", "yes", "on"}:
        add("TGA-PUBLIC-SIGNUP", "HIGH", "PUBLIC_REGISTER_ENABLED=True allows unauthenticated public registration.",
            "Set PUBLIC_REGISTER_ENABLED=False for private teams.")

    scheme = env.get("TAIGA_SITES_SCHEME", "https").lower()
    raw_dom = env.get("TAIGA_SITES_DOMAIN", "").strip().lower()
    domain = raw_dom[1:].split("]", 1)[0] if raw_dom.startswith("[") else raw_dom.split(":")[0]
    if scheme == "http" and domain not in LOOPBACK:
        add("TGA-HTTP-SCHEME", "HIGH", f"TAIGA_SITES_SCHEME=http on non-loopback domain '{domain}'.",
            "Terminate TLS and set TAIGA_SITES_SCHEME=https.")

    pg_pw = env.get("POSTGRES_PASSWORD", "")
    if pg_pw.lower() in WEAK_SECRETS or len(pg_pw) < 12:
        add("TGA-WEAK-PG-PASS", "CRITICAL", "POSTGRES_PASSWORD is missing, weak, or < 12 chars.",
            "Use a >= 16-char random PostgreSQL password.")

    rmq_pw = env.get("RABBITMQ_PASS", "")
    if rmq_pw and (rmq_pw.lower() in WEAK_SECRETS or len(rmq_pw) < 12):
        add("TGA-WEAK-RMQ-PASS", "HIGH", "RABBITMQ_PASS is weak or < 12 chars.",
            "Use a >= 16-char random RabbitMQ password.")

    if env.get("EMAIL_HOST") and env.get("EMAIL_USE_TLS", "True").lower() in {"false", "0", "no", "off"} and env.get("EMAIL_USE_SSL", "False").lower() not in {"true", "1", "yes", "on"}:
        add("TGA-SMTP-NO-TLS", "MEDIUM", "SMTP EMAIL_HOST configured with neither EMAIL_USE_TLS nor EMAIL_USE_SSL.",
            "Enable EMAIL_USE_TLS=True or EMAIL_USE_SSL=True.")

    if env.get("DEBUG", "False").lower() in {"true", "1", "yes", "on"}:
        add("TGA-DEBUG-TRUE", "HIGH", "Django DEBUG=True exposes stack traces and internal settings.",
            "Set DEBUG=False in production.")
    return findings


def self_test() -> int:
    insecure = """
TAIGA_SECRET_KEY=taiga-secret-key
PUBLIC_REGISTER_ENABLED=True
TAIGA_SITES_SCHEME=http
TAIGA_SITES_DOMAIN=agile.example.com
POSTGRES_PASSWORD=taiga
RABBITMQ_PASS=taiga
EMAIL_HOST=smtp.example.com
EMAIL_USE_TLS=False
DEBUG=True
"""
    hardened = """
TAIGA_SECRET_KEY=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d7e6f5a4b
PUBLIC_REGISTER_ENABLED=False
TAIGA_SITES_SCHEME=https
TAIGA_SITES_DOMAIN=agile.example.com
POSTGRES_PASSWORD=K9xR4mQ7vL2pZ8wN5yB3
RABBITMQ_PASS=R7vL2pZ8wN5yB3cD6fG1
EMAIL_HOST=smtp.example.com
EMAIL_USE_TLS=True
DEBUG=False
"""
    fb, fg = audit_env(parse_env(insecure)), audit_env(parse_env(hardened))
    assert len(fb) == 7, f"Expected 7, got {len(fb)}: {[x['id'] for x in fb]}"
    assert len(fg) == 0, f"Expected 0, got {len(fg)}: {[x['id'] for x in fg]}"
    print(f"TAIGA SELF-TEST PASS: insecure={len(fb)}, hardened={len(fg)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Taiga .env Security Auditor")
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
