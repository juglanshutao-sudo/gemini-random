#!/usr/bin/env python3
"""
P05: ownCloud Infinite Scale (oCIS) Self-Hosted Cloud (.env) Security Auditor
Batch: 20261231-gem-60f3 (gem60f3) — V3 Hardened
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}
WEAK_SECRETS = {"", "admin", "changeme", "secret", "ocis", "password", "123456"}
TRUE_STRS = {"true", "1", "yes", "on"}
FALSE_STRS = {"false", "0", "no", "off"}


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

    if _parse_bool(norm.get("OCIS_INSECURE"), default=False):
        add("OCIS-INSECURE-TLS", "CRITICAL", "OCIS_INSECURE=true disables internal/external TLS certificate verification.",
            "Set OCIS_INSECURE=false and configure trusted CA certificates.")

    if not _parse_bool(norm.get("PROXY_TLS"), default=True):
        add("OCIS-PROXY-NO-TLS", "HIGH", "PROXY_TLS=false serves oCIS proxy over plaintext HTTP.",
            "Enable PROXY_TLS=true or enforce strict TLS termination on a trusted loopback reverse proxy.")

    url = norm.get("OCIS_URL", "")
    if url:
        try:
            u = urlparse(url)
            if (u.scheme or "").lower() == "http" and (u.hostname or "").lower() not in LOOPBACK:
                add("OCIS-HTTP-URL", "HIGH", f"OCIS_URL uses plaintext HTTP ('{url}').",
                    "Set OCIS_URL=https://... for non-loopback deployments.")
        except ValueError:
            add("OCIS-HTTP-URL", "MEDIUM", f"OCIS_URL is malformed ('{url}').", "Fix OCIS_URL syntax.")

    if "IDM_ADMIN_PASSWORD" in norm:
        pw = norm.get("IDM_ADMIN_PASSWORD", "")
        if pw.lower() in WEAK_SECRETS or len(pw) < 12:
            add("OCIS-WEAK-ADMIN-PASS", "CRITICAL", "IDM_ADMIN_PASSWORD is empty, weak/default, or < 12 chars.",
                "Use a >= 16-char random admin password and rotate after bootstrap.")

    if _parse_bool(norm.get("PROXY_ENABLE_BASIC_AUTH"), default=False):
        add("OCIS-BASIC-AUTH", "HIGH", "PROXY_ENABLE_BASIC_AUTH=true weakens OIDC/OAuth2 protection against credential stuffing.",
            "Disable PROXY_ENABLE_BASIC_AUTH in production.")

    if _parse_bool(norm.get("IDM_CREATE_DEMO_USERS"), default=False):
        add("OCIS-DEMO-USERS", "CRITICAL", "IDM_CREATE_DEMO_USERS=true provisions default demo accounts with known passwords.",
            "Set IDM_CREATE_DEMO_USERS=false in production.")

    if norm.get("OCIS_LOG_LEVEL", "info").lower() in {"debug", "trace"}:
        add("OCIS-DEBUG-LOG", "LOW", f"OCIS_LOG_LEVEL='{norm.get('OCIS_LOG_LEVEL')}' may log sensitive auth metadata.",
            "Set OCIS_LOG_LEVEL=info or warn in production.")

    return findings


def self_test() -> int:
    bad = """
ocis_insecure=yes
PROXY_TLS=no
OCIS_URL="http://cloud.example.com" # inline
IDM_ADMIN_PASSWORD=""
PROXY_ENABLE_BASIC_AUTH=on
IDM_CREATE_DEMO_USERS=1
OCIS_LOG_LEVEL=debug
"""
    good = """
OCIS_INSECURE=false
PROXY_TLS=true
OCIS_URL=https://cloud.example.com
IDM_ADMIN_PASSWORD='K9xR4m\\Q7vL2pZ8wN5yB3'
PROXY_ENABLE_BASIC_AUTH=off
IDM_CREATE_DEMO_USERS=no
OCIS_LOG_LEVEL=info
"""
    parsed_good = parse_env(good)
    assert parsed_good["IDM_ADMIN_PASSWORD"] == r"K9xR4m\Q7vL2pZ8wN5yB3", "Single-quoted backslash must stay literal"
    fb, fg = audit_env(parse_env(bad)), audit_env(parsed_good)
    assert len(fb) == 7, f"Expected 7, got {len(fb)}: {[x['id'] for x in fb]}"
    assert len(fg) == 0, f"Expected 0, got {len(fg)}: {[x['id'] for x in fg]}"
    print(f"OCIS SELF-TEST PASS: insecure={len(fb)}, hardened={len(fg)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="oCIS .env Security Auditor")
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
