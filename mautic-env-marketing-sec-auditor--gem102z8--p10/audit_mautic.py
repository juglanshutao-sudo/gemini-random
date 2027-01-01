#!/usr/bin/env python3
"""Mautic .env Marketing Automation Security Auditor (gem102z8--p10).

Audits Mautic environment configuration files (.env / .env.local) for debug/dev
exposure, weak APP_SECRET/MAUTIC_SECRET_KEY, plaintext DB credentials & TLS,
HTTP site URL, wildcard trusted proxies, CORS restrictions, Basic Auth on API,
unencrypted mailer DSN, and GDPR IP anonymization / cookie flags.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]", ""}
WEAK_SECRETS = {
    "thistokenisnotsosecretchangeit",
    "changeme",
    "secret",
    "mautic",
    "default",
    "password",
    "example",
}
SEVERITY_WEIGHTS = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 7, "LOW": 3}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str
    line: Optional[int] = None


def _parse_env_value(raw: str) -> str:
    val = raw.strip()
    if not val:
        return ""
    if val[0] in ('"', "'"):
        quote = val[0]
        out: List[str] = []
        i = 1
        esc = False
        while i < len(val):
            ch = val[i]
            if esc:
                out.append(ch)
                esc = False
            elif ch == "\\" and quote == '"':
                esc = True
            elif ch == quote:
                break
            else:
                out.append(ch)
            i += 1
        return "".join(out)
    for i, ch in enumerate(val):
        if ch == "#" and (i == 0 or val[i - 1].isspace()):
            return val[:i].strip()
    return val.strip()


def parse_dotenv(text: str) -> Tuple[Dict[str, str], Dict[str, int]]:
    env: Dict[str, str] = {}
    lines: Dict[str, int] = {}
    for lineno, raw in enumerate(text.splitlines(), start=1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("export "):
            s = s[7:].strip()
        if "=" not in s:
            continue
        k, v = s.split("=", 1)
        key = k.strip().upper()
        env[key] = _parse_env_value(v)
        lines[key] = lineno
    return env, lines


def _is_secret_ref(val: str) -> bool:
    s = val.strip()
    return bool(re.match(r"^\$\{[A-Za-z_][A-Za-z0-9_]*\}$", s)) or s.startswith("file:/") or s.startswith("vault:")


def _is_truthy(val: Optional[str]) -> bool:
    return (val or "").strip().lower() in {"1", "true", "yes", "on"}


def _is_falsy(val: Optional[str]) -> bool:
    return (val or "").strip().lower() in {"0", "false", "no", "off"}


def _is_loopback(host: Optional[str]) -> bool:
    h = (host or "").strip().lower()
    return h in LOOPBACK_HOSTS or h.startswith("127.")


def audit_env(text: str) -> Dict[str, object]:
    env, lines = parse_dotenv(text)
    findings: List[Finding] = []

    def add(rule_id: str, severity: str, key: str, msg: str, rem: str) -> None:
        findings.append(
            Finding(
                rule_id=rule_id,
                severity=severity,
                key=key,
                message=msg,
                remediation=rem,
                line=lines.get(key),
            )
        )

    # MAU-001: APP_ENV / APP_DEBUG
    app_env = env.get("APP_ENV", "").strip().lower()
    if app_env in {"dev", "test"}:
        add("MAU-001", "CRITICAL", "APP_ENV", f"APP_ENV='{app_env}' enables Symfony profiler/debug toolbar.", "Set APP_ENV=prod in production.")
    if _is_truthy(env.get("APP_DEBUG")) or _is_truthy(env.get("MAUTIC_DEBUG")):
        add("MAU-001", "CRITICAL", "APP_DEBUG", "Debug mode is enabled, leaking stack traces and environment variables.", "Set APP_DEBUG=0 and MAUTIC_DEBUG=0.")

    # MAU-002: Secret key strength
    sk_key = "MAUTIC_SECRET_KEY" if "MAUTIC_SECRET_KEY" in env else "APP_SECRET"
    sk = env.get(sk_key, "")
    if not sk:
        add("MAU-002", "CRITICAL", sk_key, f"{sk_key} is missing; CSRF and remember-me tokens are insecure.", f"Set {sk_key} to a >=32-byte random secret via secret manager.")
    elif not _is_secret_ref(sk):
        if len(sk) < 32 or any(m in sk.lower() for m in WEAK_SECRETS):
            add("MAU-002", "CRITICAL", sk_key, f"{sk_key} is shorter than 32 chars or matches a default placeholder.", "Generate a 256-bit random secret and store outside source control.")

    # MAU-003: DB credentials & TLS
    db_url = env.get("DATABASE_URL", "")
    if db_url and not _is_secret_ref(db_url):
        try:
            u = urlparse(db_url)
            if u.password and not _is_secret_ref(u.password):
                add("MAU-003", "HIGH", "DATABASE_URL", "DATABASE_URL embeds a literal plaintext password.", "Use secret injection (${DB_URL}) or mounted secret files.")
            qs = {k.lower(): [x.lower() for x in v] for k, v in parse_qs(u.query).items()}
            sslmodes = qs.get("sslmode", qs.get("ssl-mode", [""]))
            sslmode = sslmodes[-1]
            if any(m not in {"require", "required", "verify-ca", "verify-full"} for m in sslmodes if m):
                sslmode = next(m for m in sslmodes if m not in {"require", "required", "verify-ca", "verify-full"})
            if u.hostname and not _is_loopback(u.hostname) and sslmode not in {"require", "required", "verify-ca", "verify-full"}:
                add("MAU-003", "CRITICAL", "DATABASE_URL", f"Remote DB host '{u.hostname}' lacks enforced TLS.", "Append ?sslmode=verify-full (or ssl-mode=REQUIRED) to DATABASE_URL.")
        except ValueError:
            add("MAU-003", "HIGH", "DATABASE_URL", "DATABASE_URL is malformed.", "Fix DATABASE_URL syntax and URL-encode special characters.")
    if env.get("MAUTIC_DB_PASSWORD") and not _is_secret_ref(env["MAUTIC_DB_PASSWORD"]):
        if len(env["MAUTIC_DB_PASSWORD"]) < 12 or env["MAUTIC_DB_PASSWORD"].lower() in WEAK_SECRETS:
            add("MAU-003", "CRITICAL", "MAUTIC_DB_PASSWORD", "MAUTIC_DB_PASSWORD is weak or default.", "Use a strong secret injected via runtime secret store.")

    # MAU-004: Site URL HTTPS & Trusted Proxies
    site_key = "MAUTIC_URL" if "MAUTIC_URL" in env else "MAUTIC_SITE_URL"
    site_url = env.get(site_key, "")
    if site_url:
        try:
            su = urlparse(site_url)
            if su.scheme == "http" and not _is_loopback(su.hostname):
                add("MAU-004", "HIGH", site_key, f"{site_key}='{site_url}' uses plaintext HTTP.", "Use https:// for tracking pixels, forms, and admin login.")
        except ValueError:
            pass
    proxies = env.get("MAUTIC_TRUSTED_PROXIES", "")
    if "*" in proxies or "0.0.0.0/0" in proxies or "::/0" in proxies:
        add("MAU-004", "HIGH", "MAUTIC_TRUSTED_PROXIES", f"MAUTIC_TRUSTED_PROXIES='{proxies}' trusts arbitrary X-Forwarded-For headers.", "Restrict MAUTIC_TRUSTED_PROXIES to exact reverse-proxy CIDR/IPs.")

    # MAU-005: CORS configuration
    if _is_falsy(env.get("MAUTIC_CORS_RESTRICT_DOMAINS")):
        add("MAU-005", "HIGH", "MAUTIC_CORS_RESTRICT_DOMAINS", "CORS domain restriction is disabled.", "Set MAUTIC_CORS_RESTRICT_DOMAINS=1 and list explicit domains.")
    if "*" in env.get("MAUTIC_CORS_VALID_DOMAINS", ""):
        add("MAU-005", "HIGH", "MAUTIC_CORS_VALID_DOMAINS", "MAUTIC_CORS_VALID_DOMAINS contains wildcard '*'.", "Specify exact allowed marketing frontend origins.")

    # MAU-006: API Basic Auth
    if _is_truthy(env.get("MAUTIC_API_ENABLED")) and _is_truthy(env.get("MAUTIC_API_ENABLE_BASIC_AUTH")):
        add("MAU-006", "HIGH", "MAUTIC_API_ENABLE_BASIC_AUTH", "HTTP Basic Auth is enabled for Mautic API (long-lived credential exposure risk).", "Disable MAUTIC_API_ENABLE_BASIC_AUTH=0 and use OAuth 2.0 client credentials.")

    # MAU-007: Mailer DSN encryption
    mailer = env.get("MAUTIC_MAILER_DSN", "") or env.get("MAILER_DSN", "")
    if mailer and not _is_secret_ref(mailer):
        if "verify_peer=0" in mailer.lower() or "verify_peer=false" in mailer.lower():
            add("MAU-007", "HIGH", "MAUTIC_MAILER_DSN", "Mailer DSN disables TLS certificate verification (verify_peer=0).", "Remove verify_peer=0 and validate SMTP server certificates.")
        elif mailer.lower().startswith("smtp://") and (urlparse(mailer).port == 25):
            add("MAU-007", "MEDIUM", "MAUTIC_MAILER_DSN", "Mailer DSN uses plaintext smtp:// on port 25.", "Use smtps:// (port 465) or TLS-enforced submission (port 587).")

    # MAU-008: GDPR IP anonymization & cookie security
    if _is_falsy(env.get("MAUTIC_ANONYMIZE_IP")):
        add("MAU-008", "LOW", "MAUTIC_ANONYMIZE_IP", "MAUTIC_ANONYMIZE_IP is disabled (stores full visitor IP addresses).", "Enable MAUTIC_ANONYMIZE_IP=1 to reduce GDPR/privacy exposure.")
    if _is_falsy(env.get("MAUTIC_COOKIE_SECURE")):
        add("MAU-008", "MEDIUM", "MAUTIC_COOKIE_SECURE", "MAUTIC_COOKIE_SECURE=0 allows tracking/session cookies over HTTP.", "Set MAUTIC_COOKIE_SECURE=1.")

    penalty = sum(SEVERITY_WEIGHTS.get(f.severity, 0) for f in findings)
    score = max(0, 100 - penalty)
    risk = "LOW"
    for sev in ("CRITICAL", "HIGH", "MEDIUM"):
        if any(f.severity == sev for f in findings):
            risk = sev
            break
    return {"score": score, "risk_level": risk, "finding_count": len(findings), "findings": [asdict(f) for f in findings]}


def run_self_test() -> None:
    insecure = """
APP_ENV=dev
APP_DEBUG=1
MAUTIC_SECRET_KEY="ThisTokenIsNotSoSecretChangeIt"
DATABASE_URL="mysql://mautic:P@ss#123@db.marketing.internal:3306/mautic"
MAUTIC_URL=http://mkt.example.com
MAUTIC_TRUSTED_PROXIES=["0.0.0.0/0"]
MAUTIC_CORS_RESTRICT_DOMAINS=0
MAUTIC_CORS_VALID_DOMAINS=["*"]
MAUTIC_API_ENABLED=1
MAUTIC_API_ENABLE_BASIC_AUTH=1
MAUTIC_MAILER_DSN="smtp://user:pass@mail.example.com:25?verify_peer=0"
MAUTIC_ANONYMIZE_IP=0
MAUTIC_COOKIE_SECURE=0
"""
    r_bad = audit_env(insecure)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    for exp in ("MAU-001", "MAU-002", "MAU-003", "MAU-004", "MAU-005", "MAU-006", "MAU-007", "MAU-008"):
        assert exp in ids, f"Missing {exp}: {ids}"

    hardened = """
APP_ENV=prod
APP_DEBUG=0
MAUTIC_SECRET_KEY=${MAUTIC_SECRET_KEY}
DATABASE_URL=${MAUTIC_DB_URL}
MAUTIC_URL=https://mkt.example.com
MAUTIC_TRUSTED_PROXIES=["10.0.1.10/32"]
MAUTIC_CORS_RESTRICT_DOMAINS=1
MAUTIC_CORS_VALID_DOMAINS=["https://www.example.com"]
MAUTIC_API_ENABLED=1
MAUTIC_API_ENABLE_BASIC_AUTH=0
MAUTIC_MAILER_DSN=${MAUTIC_MAILER_DSN}
MAUTIC_ANONYMIZE_IP=1
MAUTIC_COOKIE_SECURE=1
"""
    r_good = audit_env(hardened)
    assert r_good["finding_count"] == 0 and r_good["score"] == 100, f"Hardened failed: {r_good}"

    print(
        f"MAUTIC_AUDIT_SELF_TEST PASS | insecure_findings={r_bad['finding_count']} "
        f"| hardened_score={r_good['score']}"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit Mautic .env configuration for security misconfigurations.")
    ap.add_argument("env_file", nargs="?", help="Path to Mautic .env file")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = ap.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.env_file:
        ap.error("Provide .env path or --self-test.")

    report = audit_env(Path(args.env_file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Mautic Security Score: {report['score']}/100 ({report['risk_level']})")
        for f in report["findings"]:
            loc = f" (line {f['line']})" if f["line"] else ""
            print(f"  [{f['severity']}] {f['rule_id']} {f['key']}{loc}: {f['message']}")
    return 1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in report["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
