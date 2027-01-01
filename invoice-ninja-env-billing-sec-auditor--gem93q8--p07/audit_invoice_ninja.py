#!/usr/bin/env python3
"""Invoice Ninja v5 .env Security Auditor (P07 / gem93q8).

Offline static security auditor for self-hosted Invoice Ninja v5 `.env` files.
Quote-aware parser supporting `export KEY=VAL`, inline comments, and duplicate detection.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
WEAK_PASSWORDS = {
    "", "ninja", "secret", "password", "root", "changeme", "change_me",
    "invoiceninja", "123456", "admin", "null", "none", "example",
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


def parse_env(text: str) -> tuple[dict[str, str], list[str], list[str]]:
    env: dict[str, str] = {}
    dups: list[str] = []
    errors: list[str] = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", line)
        if not m:
            errors.append(f"Line {lineno}: cannot parse '{raw[:40]}'")
            continue
        k, rest = m.group(1), m.group(2).strip()
        if rest and rest[0] in ("'", '"'):
            quote = rest[0]
            val_chars: list[str] = []
            escaped = False
            closed = False
            close_idx = -1
            esc_map = {"n": "\n", "r": "\r", "t": "\t", '"': '"', "\\": "\\", "$": "$"}
            for i_ch, ch in enumerate(rest[1:], start=1):
                if escaped:
                    val_chars.append(esc_map.get(ch, ch))
                    escaped = False
                elif ch == "\\" and quote == '"':
                    escaped = True
                elif ch == quote:
                    closed = True
                    close_idx = i_ch
                    break
                else:
                    val_chars.append(ch)
            if not closed:
                errors.append(f"Line {lineno}: unclosed quote for key '{k}'")
                val = rest
            else:
                trailing = rest[close_idx + 1:].strip()
                if trailing and not trailing.startswith("#"):
                    errors.append(f"Line {lineno}: unexpected trailing characters after closing quote for '{k}'")
                val = "".join(val_chars)
        else:
            # Strip unquoted inline comment
            val = re.split(r"\s+#", rest, maxsplit=1)[0].strip()
        if k in env:
            dups.append(k)
        env[k] = val
    return env, dups, errors


def _is_true(val: str) -> bool:
    return val.strip().lower() in ("1", "true", "yes", "on")


def _is_false(val: str) -> bool:
    return val.strip().lower() in ("0", "false", "no", "off")


def _valid_laravel_app_key(val: str) -> bool:
    if not val:
        return False
    low = val.lower()
    if any(p in low for p in ("somerandomstring", "change_me", "changeme", "your_app_key", "insert")):
        return False
    if val.startswith("base64:"):
        try:
            decoded = base64.b64decode(val[7:], validate=True)
            return len(decoded) == 32
        except Exception:
            return False
    return len(val) >= 32 and len(set(val)) >= 8


def audit_env(text: str) -> dict[str, Any]:
    env, dups, parse_errors = parse_env(text)
    findings: list[Finding] = []

    if parse_errors:
        findings.append(Finding(
            "INVN-00", "MEDIUM", "<parser>",
            f"Malformed .env line(s): {'; '.join(parse_errors[:3])}",
            "Fix syntax errors in .env (KEY=VALUE format)."
        ))
    if dups:
        findings.append(Finding(
            "INVN-DUP", "MEDIUM", ",".join(sorted(set(dups))),
            f"Duplicate .env keys found ({', '.join(sorted(set(dups)))}); last occurrence silently wins.",
            "Remove duplicate entries from .env."
        ))

    # INVN-01: APP_DEBUG
    if _is_true(env.get("APP_DEBUG", "")):
        findings.append(Finding(
            "INVN-01", "CRITICAL", "APP_DEBUG",
            "APP_DEBUG=true exposes detailed Laravel stack traces, environment secrets, and DB credentials.",
            "Set `APP_DEBUG=false` in production."
        ))

    # INVN-02: APP_KEY
    app_key = env.get("APP_KEY", "")
    if not _valid_laravel_app_key(app_key):
        findings.append(Finding(
            "INVN-02", "CRITICAL", "APP_KEY",
            "APP_KEY is missing, placeholder, or not a valid 32-byte base64 AES-256-CBC key.",
            "Run `php artisan key:generate --show` and set `APP_KEY=base64:...`."
        ))

    # INVN-03: DB_PASSWORD / DB_PASSWORD1
    db_pass = (env.get("DB_PASSWORD") or env.get("DB_PASSWORD1") or "").strip()
    if db_pass.lower() in WEAK_PASSWORDS or len(db_pass) < 12:
        findings.append(Finding(
            "INVN-03", "CRITICAL", "DB_PASSWORD",
            "Database password (DB_PASSWORD/DB_PASSWORD1) is missing, default ('ninja'), or shorter than 12 chars.",
            "Set a strong unique database password (>=16 random chars)."
        ))

    # INVN-04: APP_ENV
    app_env = env.get("APP_ENV", "production").lower()
    if app_env != "production":
        findings.append(Finding(
            "INVN-04", "HIGH", "APP_ENV",
            f"APP_ENV is '{app_env}' instead of 'production'.",
            "Set `APP_ENV=production` for live billing deployments."
        ))

    # INVN-05: APP_URL
    app_url = env.get("APP_URL", "")
    if not app_url:
        findings.append(Finding(
            "INVN-05", "HIGH", "APP_URL",
            "APP_URL is unset.",
            "Set `APP_URL=https://billing.example.com`."
        ))
    else:
        try:
            u = urlparse(app_url)
            if u.scheme != "https" or not u.hostname or u.hostname in ("localhost", "127.0.0.1"):
                findings.append(Finding(
                    "INVN-05", "HIGH", "APP_URL",
                    f"APP_URL ('{app_url}') does not use HTTPS on a public domain.",
                    "Use an HTTPS public domain for APP_URL (e.g. https://invoicing.example.com)."
                ))
        except ValueError:
            findings.append(Finding(
                "INVN-05", "HIGH", "APP_URL",
                f"APP_URL ('{app_url}') is not a valid URL.",
                "Fix APP_URL format to https://your-domain.tld."
            ))

    # INVN-06: REQUIRE_HTTPS
    if _is_false(env.get("REQUIRE_HTTPS", "true")):
        findings.append(Finding(
            "INVN-06", "HIGH", "REQUIRE_HTTPS",
            "REQUIRE_HTTPS=false allows unencrypted HTTP access to client invoices and payment flows.",
            "Set `REQUIRE_HTTPS=true`."
        ))

    # INVN-07: TRUSTED_PROXIES wildcard
    tp = env.get("TRUSTED_PROXIES", "").strip()
    if tp in ("*", "**"):
        findings.append(Finding(
            "INVN-07", "HIGH", "TRUSTED_PROXIES",
            f"TRUSTED_PROXIES={tp} trusts X-Forwarded-* headers from any IP (IP/Host header spoofing risk).",
            "Restrict TRUSTED_PROXIES to your reverse proxy CIDR or IP (e.g. 172.18.0.0/16 or 127.0.0.1)."
        ))

    # INVN-08: Redis password when Redis is used
    uses_redis = any(
        env.get(k, "").lower() == "redis"
        for k in ("CACHE_DRIVER", "QUEUE_CONNECTION", "SESSION_DRIVER")
    )
    redis_pass = env.get("REDIS_PASSWORD", "")
    if uses_redis and (not redis_pass or redis_pass.lower() in ("null", "none", "password", "secret")):
        findings.append(Finding(
            "INVN-08", "HIGH", "REDIS_PASSWORD",
            "Redis is enabled for cache/queue/session without a strong REDIS_PASSWORD.",
            "Configure Redis `requirepass` and set a strong `REDIS_PASSWORD`."
        ))

    # INVN-09: API_SECRET
    api_secret = env.get("API_SECRET", "")
    if not api_secret or api_secret.lower() in WEAK_PASSWORDS or len(api_secret) < 16:
        findings.append(Finding(
            "INVN-09", "MEDIUM", "API_SECRET",
            "API_SECRET is unset or shorter than 16 chars; setting it adds defense-in-depth to Invoice Ninja API endpoints.",
            "Set a random 32+ char `API_SECRET` and send it via X-API-SECRET header."
        ))

    # INVN-10: SMTP encryption
    if env.get("MAIL_MAILER", "").lower() == "smtp":
        enc = env.get("MAIL_ENCRYPTION", "").lower()
        if enc not in ("tls", "ssl", "starttls"):
            findings.append(Finding(
                "INVN-10", "MEDIUM", "MAIL_ENCRYPTION",
                f"MAIL_MAILER=smtp is configured with weak/missing MAIL_ENCRYPTION ('{enc or 'empty'}').",
                "Set `MAIL_ENCRYPTION=tls` (or `ssl`) to protect invoice emails and SMTP credentials."
            ))

    # INVN-11: Deprecated PhantomJS PDF generation
    if _is_true(env.get("PHANTOMJS_PDF_GENERATION", "false")):
        findings.append(Finding(
            "INVN-11", "MEDIUM", "PHANTOMJS_PDF_GENERATION",
            "PHANTOMJS_PDF_GENERATION=true uses deprecated PhantomJS (unpatched SSRF/XSS attack surface).",
            "Set `PHANTOMJS_PDF_GENERATION=false` and use `PDF_GENERATOR=snappdf` or `hosted_ninja`."
        ))

    # INVN-12: Verbose logging in production
    if env.get("LOG_LEVEL", "").lower() == "debug":
        findings.append(Finding(
            "INVN-12", "LOW", "LOG_LEVEL",
            "LOG_LEVEL=debug may persist sensitive billing tokens or customer PII into log files.",
            "Set `LOG_LEVEL=error` or `warning` in production."
        ))

    return _summarize(findings)


def _summarize(findings: list[Finding]) -> dict[str, Any]:
    penalty = sum(SEVERITY_PENALTY.get(f.severity, 5) for f in findings)
    score = max(0, 100 - penalty)
    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 60 else "D" if score >= 40 else "F"
    counts = {lvl: sum(1 for f in findings if f.severity == lvl) for lvl in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    return {
        "score": score,
        "grade": grade,
        "counts": counts,
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> int:
    insecure = """
APP_ENV=local
APP_DEBUG=true
APP_KEY=SomeRandomString
APP_URL=http://localhost:8000
REQUIRE_HTTPS=false
TRUSTED_PROXIES=*
DB_PASSWORD=ninja
CACHE_DRIVER=redis
REDIS_PASSWORD=null
API_SECRET=short
MAIL_MAILER=smtp
MAIL_ENCRYPTION=null
PHANTOMJS_PDF_GENERATION=true
LOG_LEVEL=debug
"""
    r_bad = audit_env(insecure)
    bad_ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {f"INVN-{i:02d}" for i in range(1, 13)}
    assert expected.issubset(bad_ids), f"Missing rules: {expected - bad_ids}"
    assert r_bad["score"] == 0 and r_bad["grade"] == "F"

    valid_key = "base64:" + base64.b64encode(b"0123456789abcdef0123456789abcdef").decode()
    hardened = f"""
export APP_ENV=production
APP_DEBUG=false # production
APP_KEY="{valid_key}"
APP_URL=https://billing.example.org
REQUIRE_HTTPS=true
TRUSTED_PROXIES=172.18.0.10
DB_PASSWORD="Str0ng!Billing#Pass92"
CACHE_DRIVER=redis
REDIS_PASSWORD="R3d!s#Secure98765432"
API_SECRET="a9f8e7d6c5b4a3f2e1d0c9b8a7f6e5d4"
MAIL_MAILER=smtp
MAIL_ENCRYPTION=tls
PHANTOMJS_PDF_GENERATION=false
LOG_LEVEL=error
"""
    r_good = audit_env(hardened)
    assert r_good["score"] == 100 and r_good["grade"] == "A", f"Unexpected findings: {r_good['findings']}"

    # Duplicate key + malformed line
    r_edge = audit_env(hardened + "\nAPP_DEBUG=true\nBROKEN_LINE\n")
    edge_ids = {f["rule_id"] for f in r_edge["findings"]}
    assert "INVN-DUP" in edge_ids and "INVN-00" in edge_ids and "INVN-01" in edge_ids

    print(f"SELF-TEST PASS: insecure_score={r_bad['score']} ({len(r_bad['findings'])} findings), hardened_score={r_good['score']}, edge_caught=True")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Invoice Ninja v5 .env Security Auditor")
    ap.add_argument("env_file", nargs="?", help="Path to Invoice Ninja .env file")
    ap.add_argument("--json", action="store_true", help="Output report as JSON")
    ap.add_argument("--strict", action="store_true", help="Exit 1 if CRITICAL or HIGH findings exist")
    ap.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = ap.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.env_file:
        ap.error("Provide an .env path or use --self-test")

    text = Path(args.env_file).read_text(encoding="utf-8")
    report = audit_env(text)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Invoice Ninja Security Audit | Score: {report['score']}/100 (Grade {report['grade']})")
        print(f"Counts: {report['counts']}")
        for f in report["findings"]:
            print(f"  [{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
            print(f"      Fix: {f['remediation']}")
    if args.strict and (report["counts"]["CRITICAL"] > 0 or report["counts"]["HIGH"] > 0):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
