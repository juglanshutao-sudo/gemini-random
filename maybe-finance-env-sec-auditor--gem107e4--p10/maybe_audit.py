#!/usr/bin/env python3
"""Maybe Finance .env Security Auditor (P10).
Single-pass quote/escape-aware dotenv security auditor for self-hosted Maybe Finance Rails deployments.
"""
import argparse, json, re, sys
from typing import Dict, List
from urllib.parse import urlparse

def _parse_value(raw_v: str) -> str:
    v = raw_v.strip()
    if not v:
        return ""
    if v[0] in ("'", '"'):
        quote = v[0]
        out = []
        i = 1
        escaped = False
        while i < len(v):
            ch = v[i]
            if quote == '"' and escaped:
                out.append(ch)
                escaped = False
            elif quote == '"' and ch == "\\":
                escaped = True
            elif ch == quote:
                break
            else:
                out.append(ch)
            i += 1
        return "".join(out)
    # Unquoted: strip # comment anywhere (standard dotenv)
    out = []
    for ch in v:
        if ch == "#":
            break
        out.append(ch)
    return "".join(out).strip()

def parse_dotenv(text: str) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if not k:
            continue
        env[k] = _parse_value(v)
    return env

def audit_maybe_env(text: str) -> List[Dict[str, str]]:
    env = parse_dotenv(text)
    findings: List[Dict[str, str]] = []

    skb = env.get("SECRET_KEY_BASE", "").strip()
    if (not skb or not re.fullmatch(r"[0-9a-fA-F]{64,}", skb) or len(set(skb.lower())) < 8):
        findings.append({
            "rule": "MAYBE-001", "severity": "CRITICAL",
            "message": "SECRET_KEY_BASE is missing, non-hex, low-entropy, or shorter than 64 hex chars.",
            "remediation": "Generate with `openssl rand -hex 64`."
        })

    pg_pass = env.get("POSTGRES_PASSWORD", "")
    if not pg_pass or len(pg_pass) < 16 or pg_pass.lower() in ("postgres", "password", "maybe", "changeme", "secret"):
        findings.append({
            "rule": "MAYBE-002", "severity": "CRITICAL",
            "message": "POSTGRES_PASSWORD is missing, default, or weak (<16 chars).",
            "remediation": "Set a random >=24-char PostgreSQL password."
        })

    if env.get("RAILS_ENV", "production").lower() != "production":
        findings.append({
            "rule": "MAYBE-003", "severity": "HIGH",
            "message": f"RAILS_ENV is '{env.get('RAILS_ENV')}', exposing stack traces and dev middleware.",
            "remediation": "Set RAILS_ENV=production."
        })

    if env.get("RAILS_FORCE_SSL", "").lower() == "false" or env.get("RAILS_ASSUME_SSL", "").lower() == "false":
        findings.append({
            "rule": "MAYBE-004", "severity": "HIGH",
            "message": "TLS enforcement disabled (RAILS_FORCE_SSL=false or RAILS_ASSUME_SSL=false).",
            "remediation": "Set RAILS_FORCE_SSL=true and RAILS_ASSUME_SSL=true behind HTTPS reverse proxy."
        })

    if env.get("RAILS_LOG_LEVEL", "info").lower() == "debug":
        findings.append({
            "rule": "MAYBE-005", "severity": "MEDIUM",
            "message": "RAILS_LOG_LEVEL=debug may log sensitive financial account tokens or PII.",
            "remediation": "Set RAILS_LOG_LEVEL=info or warn."
        })

    domain = env.get("APP_DOMAIN", "").strip()
    if domain:
        d_low = domain.lower()
        parsed = urlparse(domain if "://" in domain else f"https://{domain}")
        host = (parsed.hostname or "").lower()
        if d_low.startswith("http://") or host in ("localhost", "127.0.0.1", "::1") or host.endswith(".localhost"):
            findings.append({
                "rule": "MAYBE-006", "severity": "MEDIUM",
                "message": f"APP_DOMAIN ('{domain}') uses insecure http:// or loopback hostname.",
                "remediation": "Set APP_DOMAIN to your production HTTPS hostname (e.g. finance.example.com)."
            })

    if env.get("SELF_HOSTED", "true").lower() == "true" and env.get("DISABLE_SIGNUPS", "false").lower() != "true":
        findings.append({
            "rule": "MAYBE-007", "severity": "HIGH",
            "message": "SELF_HOSTED instance leaves public signups open (DISABLE_SIGNUPS != true).",
            "remediation": "Set DISABLE_SIGNUPS=true after creating your household account."
        })

    bind_raw = env.get("BIND_ADDRESS", "").strip()
    if bind_raw:
        # Normalize [::]:3000, [::], 0.0.0.0:3000, 0.0.0.0, ::
        b_norm = bind_raw
        if b_norm.startswith("["):
            b_norm = b_norm.split("]", 1)[0].lstrip("[")
        elif b_norm.count(":") == 1:
            b_norm = b_norm.split(":", 1)[0]
        if b_norm in ("0.0.0.0", "::"):
            findings.append({
                "rule": "MAYBE-008", "severity": "MEDIUM",
                "message": f"BIND_ADDRESS ('{bind_raw}') exposes Rails on wildcard interface instead of loopback.",
                "remediation": "Bind to 127.0.0.1 and publish only through a TLS reverse proxy."
            })

    return findings

def self_test() -> None:
    insecure = """
# Maybe Finance insecure dev config
export SECRET_KEY_BASE="not-hex-zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz" # trailing comment
POSTGRES_PASSWORD='postgres' # trailing comment
RAILS_ENV=development#unspaced-comment
RAILS_FORCE_SSL=false
RAILS_ASSUME_SSL=false
RAILS_LOG_LEVEL=debug
APP_DOMAIN=HTTP://localhost:3000
SELF_HOSTED=true
DISABLE_SIGNUPS=false
BIND_ADDRESS=[::]:3000
"""
    hardened = """
SECRET_KEY_BASE="4f9c2e1b8d6f0a3c5e7b9d1f3a5c7e9b1d3f5a7c9e1b3d5f7a9c1e3b5d7f9a12" # safe comment
POSTGRES_PASSWORD="K9#mP2$vL8@qR5!xW3^nB7&zT4"
RAILS_ENV=production
RAILS_FORCE_SSL=true
RAILS_ASSUME_SSL=true
RAILS_LOG_LEVEL=info
APP_DOMAIN=notlocalhost.example.com
SELF_HOSTED=true
DISABLE_SIGNUPS=true
BIND_ADDRESS=127.0.0.1:3000
"""
    bad = audit_maybe_env(insecure)
    good = audit_maybe_env(hardened)
    rules = {f["rule"] for f in bad}
    expected = {f"MAYBE-00{i}" for i in range(1, 9)}
    assert expected == rules, f"Mismatch: {expected ^ rules}"
    assert len(good) == 0, f"Hardened had findings: {good}"
    print(f"P10 Maybe Finance self-test PASS (insecure={len(bad)} findings, hardened=0, parser_edge_cases=OK)")

def main():
    ap = argparse.ArgumentParser(description="Maybe Finance .env Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to .env file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide a .env path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        findings = audit_maybe_env(f.read())
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for item in findings:
            print(f"[{item['severity']}] {item['rule']}: {item['message']}")
    sys.exit(1 if findings else 0)

if __name__ == "__main__":
    main()
