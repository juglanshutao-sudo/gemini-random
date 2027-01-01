#!/usr/bin/env python3
"""Lychee .env Self-Hosted Photo Gallery Security Auditor (gem100x6-p10).

Offline static security auditor for self-hosted Lychee (Laravel photo management) .env files.
Audits APP_DEBUG, APP_ENV, APP_KEY, APP_URL HTTPS, DB credentials, SESSION_SECURE_COOKIE,
TRUSTED_PROXIES, PHP/admin exposure, and S3/Object storage credentials.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

WEAK_SECRETS = {
    "", "changeme", "secret", "password", "admin", "test", "default",
    "lychee", "123456", "root", "null", "example",
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


def strip_inline_comment(val: str) -> str:
    in_q: str | None = None
    out: list[str] = []
    i = 0
    while i < len(val):
        ch = val[i]
        if ch == "\\" and in_q == '"' and i + 1 < len(val):
            out.append(ch); out.append(val[i + 1]); i += 2; continue
        if ch in ('"', "'"):
            if in_q is None: in_q = ch
            elif in_q == ch: in_q = None
            out.append(ch)
        elif ch == "#" and in_q is None:
            break
        else:
            out.append(ch)
        i += 1
    s = "".join(out).strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        s = s[1:-1]
    return s.strip()


def parse_env(text: str) -> dict[str, str]:
    cfg: dict[str, str] = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        s = re.sub(r"^export\s+", "", s)
        if "=" not in s:
            continue
        k, v = s.split("=", 1)
        cfg[k.strip().upper()] = strip_inline_comment(v)
    return cfg


def _is_true(val: str | None, default: bool = False) -> bool:
    if val is None or val == "":
        return default
    return val.strip().lower() in ("true", "1", "yes", "on")


def audit_lychee(text: str) -> list[Finding]:
    cfg = parse_env(text)
    findings: list[Finding] = []

    if _is_true(cfg.get("APP_DEBUG"), False):
        findings.append(Finding(
            "LYCHEE-001", "CRITICAL", "APP_DEBUG",
            "APP_DEBUG=true exposes Ignition/Laravel stack traces and environment variables.",
            "Set APP_DEBUG=false in production."
        ))

    if _is_true(cfg.get("DEBUGBAR_ENABLED"), False):
        findings.append(Finding(
            "LYCHEE-002", "HIGH", "DEBUGBAR_ENABLED",
            "DEBUGBAR_ENABLED=true exposes SQL queries, routes, and session diagnostics.",
            "Set DEBUGBAR_ENABLED=false."
        ))

    app_env = cfg.get("APP_ENV", "production").strip().lower()
    if app_env != "production":
        findings.append(Finding(
            "LYCHEE-003", "HIGH", "APP_ENV",
            f"APP_ENV='{app_env}' is not set to production.",
            "Set APP_ENV=production."
        ))

    app_key = cfg.get("APP_KEY", "").strip()
    key_ok = False
    if app_key.startswith("base64:"):
        try:
            key_ok = len(base64.b64decode(app_key[7:], validate=True)) >= 32
        except Exception:
            key_ok = False
    elif len(app_key) >= 32 and app_key.lower() not in WEAK_SECRETS:
        key_ok = True
    if not key_ok:
        findings.append(Finding(
            "LYCHEE-004", "CRITICAL", "APP_KEY",
            "APP_KEY is missing, invalid base64, or shorter than 32 bytes.",
            "Run 'php artisan key:generate' to set a 256-bit APP_KEY."
        ))

    app_url = cfg.get("APP_URL", "").strip()
    if app_url.lower().startswith("http://") and not re.match(r"^http://(localhost|127\.0\.0\.1)(:|/|$)", app_url, re.I):
        findings.append(Finding(
            "LYCHEE-005", "HIGH", "APP_URL",
            f"APP_URL='{app_url}' uses plaintext HTTP.",
            "Serve Lychee over HTTPS and update APP_URL=https://..."
        ))

    db_conn = cfg.get("DB_CONNECTION", "sqlite").strip().lower()
    if db_conn != "sqlite":
        db_pass = cfg.get("DB_PASSWORD", "").strip()
        if db_pass.lower() in WEAK_SECRETS or len(db_pass) < 12:
            findings.append(Finding(
                "LYCHEE-006", "CRITICAL", "DB_PASSWORD",
                f"Non-SQLite DB_CONNECTION='{db_conn}' uses a weak or short (<12 chars) DB_PASSWORD.",
                "Rotate DB_PASSWORD to a random >=16 char secret."
            ))

    if "SESSION_SECURE_COOKIE" in cfg and not _is_true(cfg.get("SESSION_SECURE_COOKIE"), True):
        findings.append(Finding(
            "LYCHEE-007", "HIGH", "SESSION_SECURE_COOKIE",
            "SESSION_SECURE_COOKIE=false permits session cookies over plaintext HTTP.",
            "Set SESSION_SECURE_COOKIE=true."
        ))

    proxies = cfg.get("TRUSTED_PROXIES", "").strip()
    if proxies in ("*", "**"):
        findings.append(Finding(
            "LYCHEE-008", "MEDIUM", "TRUSTED_PROXIES",
            "TRUSTED_PROXIES='*' trusts arbitrary X-Forwarded-* headers from untrusted clients.",
            "Pin TRUSTED_PROXIES to your reverse proxy IP/CIDR."
        ))

    if "SECURITY_HEADER_HSTS_ENABLE" in cfg and not _is_true(cfg.get("SECURITY_HEADER_HSTS_ENABLE"), True):
        findings.append(Finding(
            "LYCHEE-009", "MEDIUM", "SECURITY_HEADER_HSTS_ENABLE",
            "SECURITY_HEADER_HSTS_ENABLE=false disables HSTS protection.",
            "Enable SECURITY_HEADER_HSTS_ENABLE=true on HTTPS deployments."
        ))

    s3_id = cfg.get("AWS_ACCESS_KEY_ID", "").strip()
    s3_secret = cfg.get("AWS_SECRET_ACCESS_KEY", "").strip()
    if (s3_id and not s3_secret) or (s3_secret and (s3_secret.lower() in WEAK_SECRETS or len(s3_secret) < 16)):
        findings.append(Finding(
            "LYCHEE-010", "HIGH", "AWS_SECRET_ACCESS_KEY",
            "AWS_SECRET_ACCESS_KEY appears weak or placeholder.",
            "Provision a scoped IAM/S3 secret key (>=20 chars)."
        ))

    return findings


def _self_test() -> None:
    bad_env = """
APP_ENV=local
APP_DEBUG=true
DEBUGBAR_ENABLED=true
APP_KEY=short
APP_URL=http://photos.example.com
DB_CONNECTION=mysql
DB_PASSWORD=lychee
SESSION_SECURE_COOKIE=false
TRUSTED_PROXIES=*
SECURITY_HEADER_HSTS_ENABLE=false
AWS_SECRET_ACCESS_KEY=changeme
"""
    f1 = audit_lychee(bad_env)
    ids1 = {f.rule_id for f in f1}
    for r in ("LYCHEE-001", "LYCHEE-002", "LYCHEE-003", "LYCHEE-004", "LYCHEE-005",
              "LYCHEE-006", "LYCHEE-007", "LYCHEE-008", "LYCHEE-009", "LYCHEE-010"):
        assert r in ids1, f"Missing {r} in {ids1}"

    good_key = base64.b64encode(b"abcdef0123456789abcdef0123456789").decode()
    good_env = f"""
export APP_ENV=production
export APP_DEBUG=false
export DEBUGBAR_ENABLED=false
export APP_KEY="base64:{good_key}"
export APP_URL=https://photos.example.com
export DB_CONNECTION=pgsql
export DB_PASSWORD="M8_kL2-pQ9wN4xR7vZ1s"
export SESSION_SECURE_COOKIE=true
export TRUSTED_PROXIES=127.0.0.1
export SECURITY_HEADER_HSTS_ENABLE=true
"""
    f2 = audit_lychee(good_env)
    assert f2 == [], f"Expected 0 findings, got {f2}"
    print("Lychee Security Auditor self-test PASS (2/2 scenarios, 10 rules verified)")


def main() -> int:
    ap = argparse.ArgumentParser(description="Lychee .env Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to Lychee .env")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        _self_test()
        return 0
    if not args.file:
        ap.print_help()
        return 2
    findings = audit_lychee(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2, ensure_ascii=False))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message} -> {f.remediation}")
        if not findings:
            print("OK: No Lychee security misconfigurations detected.")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
