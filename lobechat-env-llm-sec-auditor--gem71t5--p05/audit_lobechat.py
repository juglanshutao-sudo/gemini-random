#!/usr/bin/env python3
"""
P05: LobeChat Self-Hosted AI Chat Platform (.env) Security Auditor
Batch: 20261231-gem-71t5 (gem71t5)
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}
WEAK_SECRETS = {"", "changeme", "secret", "lobechat", "password", "123456", "lobe66", "your-secret"}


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

    # 1. Unauthenticated LLM proxy (no NextAuth and no/weak ACCESS_CODE)
    next_auth = env.get("NEXT_PUBLIC_ENABLE_NEXT_AUTH", "0").strip().lower() in {"1", "true"}
    access_code = env.get("ACCESS_CODE", "").strip()
    if not next_auth and (not access_code or access_code.lower() in WEAK_SECRETS or len(access_code) < 10):
        add("LC-NO-AUTH-GUARD", "CRITICAL", "Neither NextAuth nor a strong ACCESS_CODE (>=10 chars) protects LLM API keys.",
            "Enable NEXT_PUBLIC_ENABLE_NEXT_AUTH=1 or set a strong random ACCESS_CODE.")

    # 2. Weak/missing KEY_VAULTS_SECRET (AES-GCM encryption key for stored API keys)
    kvs = env.get("KEY_VAULTS_SECRET", "").strip()
    if kvs.lower() in WEAK_SECRETS or len(kvs) < 32 or len(set(kvs)) < 8:
        add("LC-WEAK-VAULT-SECRET", "CRITICAL", f"KEY_VAULTS_SECRET is missing, weak, or < 32 chars (len={len(kvs)}).",
            "Generate a 32-byte base64 key via `openssl rand -base64 32`.")

    # 3. Weak NEXT_AUTH_SECRET when NextAuth enabled
    if next_auth:
        nas = env.get("NEXT_AUTH_SECRET", "").strip()
        if nas.lower() in WEAK_SECRETS or len(nas) < 32 or len(set(nas)) < 8:
            add("LC-WEAK-NEXTAUTH-SECRET", "CRITICAL", "NEXT_AUTH_SECRET is missing, weak, or < 32 chars.",
                "Set NEXT_AUTH_SECRET via `openssl rand -base64 32`.")

    # 4. Plaintext HTTP APP_URL / NEXTAUTH_URL
    for key in ("APP_URL", "NEXTAUTH_URL"):
        val = env.get(key, "").strip()
        if val:
            try:
                u = urlparse(val)
                if u.scheme == "http" and (u.hostname or "").lower() not in LOOPBACK:
                    add(f"LC-HTTP-{key}", "HIGH", f"{key} uses plaintext HTTP ('{val}').",
                        f"Serve LobeChat behind HTTPS and update {key}=https://...")
            except ValueError:
                add(f"LC-INVALID-{key}", "MEDIUM", f"{key} is not a valid URL.", f"Fix {key} syntax.")

    # 5. SSRF private IP allowlist enabled
    if env.get("SSRF_ALLOW_PRIVATE_IP_ADDRESS", "0").strip().lower() in {"1", "true"}:
        add("LC-SSRF-PRIVATE-IP", "HIGH", "SSRF_ALLOW_PRIVATE_IP_ADDRESS=1 permits server-side fetches to internal/metadata IPs.",
            "Set SSRF_ALLOW_PRIVATE_IP_ADDRESS=0 and use explicit SSRF_ALLOW_IP_ADDRESS_LIST if needed.")

    # 6. Weak DATABASE_URL password or missing TLS on remote DB
    db = env.get("DATABASE_URL", "").strip()
    if db:
        try:
            du = urlparse(db)
            _ = du.port
        except ValueError:
            add("LC-INVALID-DB-URL", "MEDIUM", "DATABASE_URL could not be parsed (invalid URL or port).", "Percent-encode special characters.")
            du = None
        if du is not None:
            dhost = (du.hostname or "").lower()
            is_remote = dhost not in {"", "localhost", "127.0.0.1", "::1", "postgres", "db"}
            if (du.password and (du.password.lower() in WEAK_SECRETS or len(du.password) < 12)) or (is_remote and not du.password):
                add("LC-WEAK-DB-PASS", "CRITICAL", "DATABASE_URL contains a missing, weak, or short password (< 12 chars).",
                    "Rotate PostgreSQL credentials to a >= 16-char random password.")
            if is_remote:
                qs = parse_qs(du.query.lower(), keep_blank_values=True)
                ssl_vals = [v.strip() for v in qs.get("sslmode", [])]
                if (not ssl_vals) or ("disable" in ssl_vals) or any(v not in {"require", "verify-ca", "verify-full"} for v in ssl_vals):
                    add("LC-DB-NO-SSL", "HIGH", f"Remote DATABASE_URL host '{dhost}' disables or omits strict TLS sslmode.",
                        "Append sslmode=require or verify-full for external PostgreSQL.")

    # 7. Debug mode enabled
    if env.get("DEBUG", "").strip().lower() not in {"", "0", "false"}:
        add("LC-DEBUG-ENABLED", "LOW", "DEBUG logging is enabled in production.", "Unset DEBUG or set DEBUG=0.")

    return findings


def self_test() -> int:
    insecure = '''
ACCESS_CODE=lobe66
KEY_VAULTS_SECRET=changeme
APP_URL="http://chat.example.com" # inline
SSRF_ALLOW_PRIVATE_IP_ADDRESS=1
DATABASE_URL=postgresql://postgres:password@db.remote.example.com:5432/lobe?sslmode=disable
DEBUG=1
'''
    hardened = '''
NEXT_PUBLIC_ENABLE_NEXT_AUTH=1
NEXT_AUTH_SECRET=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d
KEY_VAULTS_SECRET=K9xR4mQ7vL2pZ8wN5yB3cD6fG1hJ0kL9mQ4xK8==
APP_URL=https://chat.example.com
SSRF_ALLOW_PRIVATE_IP_ADDRESS=0
DATABASE_URL=postgresql://lobe:K9xR4mQ7vL2pZ8wN@db.remote.example.com:5432/lobe?sslmode=require
DEBUG=0
'''
    f_bad = audit_env(parse_env(insecure))
    f_good = audit_env(parse_env(hardened))
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    bypass = audit_env(parse_env("NEXT_PUBLIC_ENABLE_NEXT_AUTH=1\nNEXT_AUTH_SECRET=" + "A"*40 + "\nKEY_VAULTS_SECRET=" + "B"*40 + "\nDATABASE_URL=postgresql://u@db.remote.example.com/lobe?note=sslmode=require&sslmode=disable"))
    b_ids = {x["id"] for x in bypass}
    assert {"LC-WEAK-VAULT-SECRET", "LC-WEAK-NEXTAUTH-SECRET", "LC-WEAK-DB-PASS", "LC-DB-NO-SSL"}.issubset(b_ids), b_ids
    print(f"LOBECHAT SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}, edge_checks=PASS")
    return 0


def main():
    ap = argparse.ArgumentParser(description="LobeChat .env Security Auditor")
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
