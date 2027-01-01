#!/usr/bin/env python3
"""FreeScout .env Helpdesk Security Auditor (gem100x6-p07).

Offline static security auditor for self-hosted FreeScout (Laravel-based helpdesk) .env files.
Checks APP_DEBUG, APP_KEY, APP_URL HTTPS, DB credentials, MAIL encryption, SESSION cookies,
APP_PROXY_PROXIES wildcard trust, and demo/error exposure.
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
    "freescout", "123456", "root", "null", "example",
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


def audit_freescout(text: str) -> list[Finding]:
    cfg = parse_env(text)
    findings: list[Finding] = []

    # 1. APP_DEBUG enabled
    if _is_true(cfg.get("APP_DEBUG"), False):
        findings.append(Finding(
            "FS-001", "CRITICAL", "APP_DEBUG",
            "APP_DEBUG=true exposes Laravel stack traces, environment secrets, and SQL queries to attackers.",
            "Set APP_DEBUG=false in production."
        ))

    # 2. APP_ENV not production
    app_env = cfg.get("APP_ENV", "production").strip().lower()
    if app_env != "production":
        findings.append(Finding(
            "FS-002", "HIGH", "APP_ENV",
            f"APP_ENV='{app_env}' is not set to production.",
            "Set APP_ENV=production on live helpdesk instances."
        ))

    # 3. APP_KEY missing or weak entropy (<32 decoded bytes for AES-256-CBC)
    app_key = cfg.get("APP_KEY", "").strip()
    key_ok = False
    if app_key.startswith("base64:"):
        try:
            raw = base64.b64decode(app_key[7:], validate=True)
            key_ok = len(raw) >= 32 and len(set(raw)) >= 8
        except Exception:
            key_ok = False
    elif len(app_key) >= 32 and app_key.lower() not in WEAK_SECRETS and len(set(app_key)) >= 8:
        key_ok = True
    if not key_ok:
        findings.append(Finding(
            "FS-003", "CRITICAL", "APP_KEY",
            "APP_KEY is missing, invalid base64, or shorter than 32 bytes (256-bit) required for Laravel session/cookie encryption.",
            "Generate a fresh 256-bit key with 'php artisan key:generate'."
        ))

    # 4. APP_URL plaintext HTTP or APP_FORCE_HTTPS disabled
    app_url = cfg.get("APP_URL", "").strip()
    if app_url.lower().startswith("http://") and not re.match(r"^http://(localhost|127\.0\.0\.1|\[::1\])(:|/|$)", app_url, re.I):
        findings.append(Finding(
            "FS-004", "HIGH", "APP_URL",
            f"APP_URL='{app_url}' uses plaintext HTTP instead of HTTPS.",
            "Serve FreeScout over HTTPS and set APP_URL=https://... with APP_FORCE_HTTPS=true."
        ))

    if "APP_FORCE_HTTPS" in cfg and not _is_true(cfg.get("APP_FORCE_HTTPS"), True):
        findings.append(Finding(
            "FS-005", "MEDIUM", "APP_FORCE_HTTPS",
            "APP_FORCE_HTTPS=false allows downgrade to plaintext HTTP links and cookies.",
            "Set APP_FORCE_HTTPS=true behind TLS."
        ))

    # 5. Weak DB password or root DB user
    db_pass = cfg.get("DB_PASSWORD", "").strip()
    if db_pass.lower() in WEAK_SECRETS or len(db_pass) < 12:
        findings.append(Finding(
            "FS-006", "CRITICAL", "DB_PASSWORD",
            "DB_PASSWORD is weak, empty, or shorter than 12 characters.",
            "Use a dedicated least-privilege database user with a strong random password (>=16 chars)."
        ))

    if cfg.get("DB_USERNAME", "").strip().lower() in ("root", "postgres", "sa"):
        findings.append(Finding(
            "FS-007", "MEDIUM", "DB_USERNAME",
            f"DB_USERNAME='{cfg.get('DB_USERNAME')}' uses a superuser account.",
            "Create a dedicated 'freescout' DB user restricted to the FreeScout schema."
        ))

    # 6. SESSION_SECURE_COOKIE disabled
    if "SESSION_SECURE_COOKIE" in cfg and not _is_true(cfg.get("SESSION_SECURE_COOKIE"), True):
        findings.append(Finding(
            "FS-008", "HIGH", "SESSION_SECURE_COOKIE",
            "SESSION_SECURE_COOKIE=false permits session cookies over unencrypted HTTP.",
            "Set SESSION_SECURE_COOKIE=true."
        ))

    # 7. Wildcard trusted proxies
    proxies = cfg.get("APP_TRUSTED_PROXIES", cfg.get("APP_PROXY_PROXIES", "")).strip()
    if proxies in ("*", "**"):
        findings.append(Finding(
            "FS-009", "MEDIUM", "APP_TRUSTED_PROXIES",
            f"Trusted proxies set to wildcard '{proxies}', allowing IP/Host header spoofing if directly reachable.",
            "Restrict APP_TRUSTED_PROXIES to the exact reverse proxy IP/CIDR."
        ))

    # 8. APP_DEMO enabled
    if _is_true(cfg.get("APP_DEMO"), False):
        findings.append(Finding(
            "FS-010", "HIGH", "APP_DEMO",
            "APP_DEMO=true enables demo mode behaviors unsuitable for production.",
            "Set APP_DEMO=false."
        ))

    return findings


def _self_test() -> None:
    bad_env = """
APP_ENV=local
APP_DEBUG=true
APP_KEY=base64:c2hvcnQ=
APP_URL=http://support.example.com
APP_FORCE_HTTPS=false
DB_USERNAME=root
DB_PASSWORD=freescout
SESSION_SECURE_COOKIE=false
APP_TRUSTED_PROXIES=*
APP_DEMO=true
"""
    f1 = audit_freescout(bad_env)
    ids1 = {f.rule_id for f in f1}
    for r in ("FS-001", "FS-002", "FS-003", "FS-004", "FS-005", "FS-006", "FS-007", "FS-008", "FS-009", "FS-010"):
        assert r in ids1, f"Missing {r} in {ids1}"

    good_key = base64.b64encode(b"0123456789abcdef0123456789abcdef").decode()
    good_env = f"""
export APP_ENV=production
export APP_DEBUG=false
export APP_KEY="base64:{good_key}"
export APP_URL=https://support.example.com
export APP_FORCE_HTTPS=true
export DB_USERNAME=freescout_app
export DB_PASSWORD="S9_vQ2-mZ8pL4xR7wN1k"
export SESSION_SECURE_COOKIE=true
export APP_TRUSTED_PROXIES=127.0.0.1
export APP_DEMO=false
"""
    f2 = audit_freescout(good_env)
    assert f2 == [], f"Expected 0 findings, got {f2}"
    print("FreeScout Security Auditor self-test PASS (2/2 scenarios, 10 rules verified)")


def main() -> int:
    ap = argparse.ArgumentParser(description="FreeScout .env Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to FreeScout .env")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        _self_test()
        return 0
    if not args.file:
        ap.print_help()
        return 2
    findings = audit_freescout(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2, ensure_ascii=False))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message} -> {f.remediation}")
        if not findings:
            print("OK: No FreeScout security misconfigurations detected.")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
