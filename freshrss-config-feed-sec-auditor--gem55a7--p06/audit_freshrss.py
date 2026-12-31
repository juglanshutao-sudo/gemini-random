#!/usr/bin/env python3
"""
P06: FreshRSS Self-Hosted Feed Aggregator (config.php / JSON) Security Auditor
Batch: 20261231-gem-55a7 (gem55a7)
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse


def parse_config(text: str) -> dict:
    stripped = text.strip()
    if stripped.startswith("{"):
        obj = json.loads(stripped)
        if not isinstance(obj, dict):
            raise ValueError("JSON config root must be an object")
        return obj
    # Strip PHP block comments and line comments before parsing ('key' => val)
    cleaned = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    cleaned = re.sub(r"(?m)^\s*(?://|#).*$", "", cleaned)
    cfg = {}
    pat = r"""['"]([a-zA-Z0-9_]+)['"]\s*=>\s*('(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|[^,\n]+)"""
    for m in re.finditer(pat, cleaned):
        key = m.group(1)
        raw = m.group(2).strip().rstrip(",")
        if not ((raw.startswith("'") and raw.endswith("'")) or (raw.startswith('"') and raw.endswith('"'))):
            raw = re.split(r"\s+(?://|#)", raw, maxsplit=1)[0].strip()
        if raw.lower() == "true":
            cfg[key] = True
        elif raw.lower() == "false":
            cfg[key] = False
        elif raw.isdigit():
            cfg[key] = int(raw)
        elif (raw.startswith("'") and raw.endswith("'")) or (raw.startswith('"') and raw.endswith('"')):
            cfg[key] = raw[1:-1]
        else:
            cfg[key] = raw
    return cfg


def audit_config(cfg: dict) -> list:
    findings = []

    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # 1. Authentication disabled
    if str(cfg.get("auth_type", "form")).lower() == "none":
        add("FRSS-AUTH-NONE", "CRITICAL", "auth_type='none' disables all authentication on FreshRSS.",
            "Set auth_type to 'form' or 'http_auth' behind an authenticating reverse proxy.")

    # 2. Anonymous reading enabled
    if cfg.get("allow_anonymous") is True:
        add("FRSS-ANON-READ", "HIGH", "allow_anonymous=true exposes personal feeds without login.",
            "Set allow_anonymous to false unless intentionally publishing a public reader.")

    # 3. Anonymous refresh enabled (DoS / outbound SSRF trigger)
    if cfg.get("allow_anonymous_refresh") is True:
        add("FRSS-ANON-REFRESH", "HIGH", "allow_anonymous_refresh=true lets unauthenticated visitors trigger outbound feed fetches.",
            "Set allow_anonymous_refresh to false and rely on cron refresh.")

    # 4. Weak or empty salt
    salt = str(cfg.get("salt", ""))
    if len(salt) < 24 or salt.lower() in {"changeme", "freshrss", "default"}:
        add("FRSS-WEAK-SALT", "HIGH", f"Cryptographic salt is missing or too short ({len(salt)} chars).",
            "Generate a >= 32-char CSPRNG salt.")

    # 5. Plaintext HTTP base_url on non-loopback host
    base_url = str(cfg.get("base_url", ""))
    if base_url:
        u = urlparse(base_url)
        host = (u.hostname or "").lower()
        if u.scheme == "http" and host not in {"localhost", "127.0.0.1", "::1"}:
            add("FRSS-HTTP-BASEURL", "HIGH", f"base_url uses plaintext HTTP on '{host}'.",
                "Enforce HTTPS on base_url and reverse proxy.")

    # 6. Unsafe autologin enabled
    if cfg.get("unsafe_autologin_enabled") is True:
        add("FRSS-UNSAFE-AUTOLOGIN", "HIGH", "unsafe_autologin_enabled=true allows insecure credential-less auto-login.",
            "Set unsafe_autologin_enabled to false.")

    # 7. Development environment mode
    if str(cfg.get("environment", "production")).lower() != "production":
        add("FRSS-DEV-ENV", "MEDIUM", f"environment='{cfg.get('environment')}' enables verbose debug stack traces.",
            "Set environment to 'production'.")

    return findings


def self_test() -> int:
    insecure_php = """<?php
return array (
  'environment' => 'development',
  'salt' => 'short123',
  'base_url' => 'http://rss.example.com',
  'auth_type' => 'none',
  'allow_anonymous' => true,
  'allow_anonymous_refresh' => true,
  'unsafe_autologin_enabled' => true,
);
"""
    hardened_php = """<?php
return array (
  'environment' => 'production',
  'salt' => 'a8f5f167f44f4964e6c998dee827110c9b1e2d3f',
  'base_url' => 'https://rss.example.com',
  // 'auth_type' => 'none',  # commented out insecure option
  'auth_type' => 'form',
  'allow_anonymous' => false,
  'allow_anonymous_refresh' => false,
  'unsafe_autologin_enabled' => false,
);
"""
    f_bad = audit_config(parse_config(insecure_php))
    f_good = audit_config(parse_config(hardened_php))
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"FRESHRSS SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="FreshRSS config.php/JSON Security Auditor")
    ap.add_argument("config", nargs="?", help="Path to config.php or JSON")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if not args.config:
        ap.error("Provide config path or --self-test")
    try:
        cfg = parse_config(Path(args.config).read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"ERROR: failed to parse {args.config}: {exc}", file=sys.stderr)
        sys.exit(2)
    findings = audit_config(cfg)
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)


if __name__ == "__main__":
    main()
