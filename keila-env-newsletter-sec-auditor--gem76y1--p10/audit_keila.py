#!/usr/bin/env python3
"""Keila Newsletter Engine (.env) Security & Hardening Auditor.

Audits self-hosted Keila (Elixir/Phoenix) newsletter platform environment
configurations for Phoenix SECRET_KEY_BASE entropy, database TLS, open
registration, SMTP credentials/TLS, URL_SCHEMA, and HCaptcha/rate limits.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import parse_qs, urlparse


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
WEAK_SECRETS = {
    "", "changeme", "secret", "password", "keila", "admin", "test", "123456",
    "supersecretkey", "your-secret-key-base",
}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0", "db", "postgres", "keila-db"}


def parse_env_text(text: str) -> Dict[str, str]:
    cfg: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key or not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key):
            continue
        if len(val) >= 2 and val[0] in ('"', "'"):
            quote = val[0]
            out_chars: List[str] = []
            i = 1
            escaped = False
            closed = False
            while i < len(val):
                ch = val[i]
                if escaped:
                    out_chars.append(ch)
                    escaped = False
                elif ch == "\\" and quote == '"':
                    escaped = True
                elif ch == quote:
                    closed = True
                    break
                else:
                    out_chars.append(ch)
                i += 1
            val = "".join(out_chars) if closed else val[1:]
        else:
            m = re.search(r"\s+#", val)
            if m:
                val = val[: m.start()].rstrip()
        cfg[key] = val
    return cfg


def _is_true(val: str | None, default: bool = False) -> bool:
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def audit_config(cfg: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # KLA-001: Weak or missing Phoenix SECRET_KEY_BASE (Phoenix requires >= 64 bytes)
    skb = cfg.get("SECRET_KEY_BASE", "").strip()
    if not skb or skb.lower() in WEAK_SECRETS or len(skb) < 64:
        findings.append(Finding(
            "KLA-001", "CRITICAL", "SECRET_KEY_BASE",
            "SECRET_KEY_BASE is missing, weak, or shorter than Phoenix's required 64-byte minimum, compromising signed cookies and CSRF tokens.",
            "Generate a 64-byte secret via `openssl rand -base64 64 | tr -d '\\n'`.",
        ))

    # KLA-002: Weak or default KEILA_PASSWORD (root admin bootstrap)
    admin_pw = cfg.get("KEILA_PASSWORD", "").strip()
    if "KEILA_PASSWORD" in cfg:
        if len(admin_pw) < 12 or admin_pw.lower() in WEAK_SECRETS:
            findings.append(Finding(
                "KLA-002", "CRITICAL", "KEILA_PASSWORD",
                "Bootstrap admin KEILA_PASSWORD is weak (<12 chars or common default).",
                "Set a >=16-character high-entropy KEILA_PASSWORD and rotate it after first login.",
            ))

    # KLA-003: Plaintext URL_SCHEMA
    url_schema = cfg.get("URL_SCHEMA", "").strip().lower()
    if url_schema == "http":
        findings.append(Finding(
            "KLA-003", "HIGH", "URL_SCHEMA",
            "URL_SCHEMA=http generates unencrypted tracking, unsubscribe, and login links.",
            "Set URL_SCHEMA=https behind a TLS-terminating reverse proxy.",
        ))

    # KLA-004: Open public registration enabled
    if _is_true(cfg.get("DISABLE_REGISTRATION"), default=False) is False:
        findings.append(Finding(
            "KLA-004", "HIGH", "DISABLE_REGISTRATION",
            "DISABLE_REGISTRATION is not true; arbitrary external users can create accounts and abuse your SMTP sender reputation.",
            "Set DISABLE_REGISTRATION=true for private/single-org newsletter deployments.",
        ))

    # KLA-005: Remote DB without TLS
    db_url = cfg.get("DB_URL", "").strip()
    db_host = cfg.get("DB_HOST", "").strip().lower()
    if db_url:
        try:
            parsed = urlparse(db_url)
            host = (parsed.hostname or "").lower()
            if host and host not in LOCAL_HOSTS:
                qs = parse_qs((parsed.query or "").lower())
                sslmodes = qs.get("sslmode", [])
                ssl_ok = any(m in {"require", "verify-ca", "verify-full"} for m in sslmodes) or "true" in qs.get("ssl", []) or _is_true(cfg.get("DB_ENABLE_SSL"), False)
                if not ssl_ok:
                    findings.append(Finding(
                        "KLA-005", "HIGH", "DB_URL",
                        f"Remote PostgreSQL DB_URL ('{host}') does not enforce TLS.",
                        "Enable DB_ENABLE_SSL=true or append ?sslmode=verify-full to DB_URL.",
                    ))
        except ValueError:
            findings.append(Finding(
                "KLA-005", "HIGH", "DB_URL",
                "DB_URL is malformed and could not be parsed.",
                "Fix DB_URL to a valid postgres:// URI.",
            ))
    elif db_host and db_host not in LOCAL_HOSTS and not _is_true(cfg.get("DB_ENABLE_SSL"), default=False):
        findings.append(Finding(
            "KLA-005", "HIGH", "DB_ENABLE_SSL",
            f"Remote database host '{db_host}' is configured without DB_ENABLE_SSL=true.",
            "Set DB_ENABLE_SSL=true for remote PostgreSQL connections.",
        ))

    # KLA-006: SMTP plaintext / no TLS
    smtp_host_raw = cfg.get("MAILER_SMTP_HOST", "").strip().lower()
    if ("MAILER_ENABLE_SSL" in cfg or "MAILER_ENABLE_STARTTLS" in cfg or (smtp_host_raw and smtp_host_raw not in LOCAL_HOSTS)):
        if not _is_true(cfg.get("MAILER_ENABLE_SSL"), False) and not _is_true(cfg.get("MAILER_ENABLE_STARTTLS"), False):
            findings.append(Finding(
                "KLA-006", "HIGH", "MAILER_ENABLE_SSL/STARTTLS",
                "Both MAILER_ENABLE_SSL and MAILER_ENABLE_STARTTLS are disabled; SMTP credentials and subscriber emails travel in plaintext.",
                "Enable MAILER_ENABLE_STARTTLS=true (port 587) or MAILER_ENABLE_SSL=true (port 465).",
            ))

    # KLA-007: Unauthenticated SMTP on non-local host
    smtp_host = cfg.get("MAILER_SMTP_HOST", "").strip().lower()
    if smtp_host and smtp_host not in LOCAL_HOSTS and not cfg.get("MAILER_SMTP_PASSWORD", "").strip():
        findings.append(Finding(
            "KLA-007", "MEDIUM", "MAILER_SMTP_PASSWORD",
            f"Remote SMTP relay '{smtp_host}' is configured without authentication credentials.",
            "Authenticate to your SMTP relay with dedicated API/SMTP credentials.",
        ))

    # KLA-008: Public double-opt-in or form spam protection missing (HCAPTCHA)
    if not cfg.get("HCAPTCHA_SITE_KEY", "").strip() and not cfg.get("CAPTCHA_SITE_KEY", "").strip():
        if not _is_true(cfg.get("DISABLE_REGISTRATION"), default=False):
            findings.append(Finding(
                "KLA-008", "MEDIUM", "HCAPTCHA_SITE_KEY",
                "No CAPTCHA key configured while registration/public forms are open, risking list-bombing spam.",
                "Configure HCAPTCHA_SITE_KEY and HCAPTCHA_SECRET_KEY (or disable public registration).",
            ))

    # KLA-009: Weak Hashids salt (predictable campaign/contact IDs)
    hashid_salt = cfg.get("HASHID_SALT", "").strip()
    if "HASHID_SALT" in cfg and (len(hashid_salt) < 16 or hashid_salt.lower() in WEAK_SECRETS):
        findings.append(Finding(
            "KLA-009", "MEDIUM", "HASHID_SALT",
            "HASHID_SALT is weak or short (<16 chars), making public campaign/contact Hashids easier to enumerate.",
            "Set HASHID_SALT to a random >=32-character string.",
        ))

    # KLA-010: Missing MAILER_FROM_EMAIL domain alignment or example.com
    from_email = cfg.get("MAILER_FROM_EMAIL", "").strip().lower()
    if from_email.endswith(("@example.com", ".example.com", "@localhost")):
        findings.append(Finding(
            "KLA-010", "LOW", "MAILER_FROM_EMAIL",
            f"MAILER_FROM_EMAIL ('{from_email}') uses a placeholder domain that will fail SPF/DKIM/DMARC.",
            "Configure MAILER_FROM_EMAIL with your verified sending domain.",
        ))

    findings.sort(key=lambda f: (SEVERITY_ORDER.get(f.severity, 9), f.rule_id))
    return findings


def summarize(findings: List[Finding]) -> Dict[str, object]:
    counts = {s: 0 for s in SEVERITY_ORDER}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    score = max(
        0,
        100 - counts["CRITICAL"] * 25 - counts["HIGH"] * 12 - counts["MEDIUM"] * 6 - counts["LOW"] * 2,
    )
    return {
        "total_findings": len(findings),
        "severity_counts": counts,
        "security_score": score,
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> Tuple[bool, str]:
    insecure = """
    export SECRET_KEY_BASE=short_secret
    KEILA_PASSWORD=keila
    URL_SCHEMA=http
    DISABLE_REGISTRATION=false
    DB_URL="postgres://keila:pw@db.mail.internal:5432/keila?sslmode=disable"
    MAILER_SMTP_HOST=smtp.mailgun.org
    MAILER_ENABLE_SSL=false
    MAILER_ENABLE_STARTTLS=false
    HASHID_SALT=123456
    MAILER_FROM_EMAIL=news@example.com
    """
    hardened = """
    SECRET_KEY_BASE="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    KEILA_PASSWORD="Strong-Unique-Admin-Passphrase-2027!"
    URL_SCHEMA=https
    DISABLE_REGISTRATION=true
    DB_URL="postgres://keila:pw@db.mail.internal:5432/keila?sslmode=verify-full"
    DB_ENABLE_SSL=true
    MAILER_SMTP_HOST=smtp.mailgun.org
    MAILER_SMTP_PASSWORD="super-secret-smtp-key"
    MAILER_ENABLE_STARTTLS=true
    MAILER_ENABLE_SSL=false
    HASHID_SALT="f0e1d2c3b4a5968778695a4b3c2d1e0f"
    MAILER_FROM_EMAIL=newsletter@acme.org
    """
    edge = """
    SECRET_KEY_BASE="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    DISABLE_REGISTRATION=true
    DB_URL="postgres://[::1"
    """
    f_bad = audit_config(parse_env_text(insecure))
    f_good = audit_config(parse_env_text(hardened))
    f_edge = audit_config(parse_env_text(edge))
    bad_ids = {f.rule_id for f in f_bad}
    expected = {"KLA-001", "KLA-002", "KLA-003", "KLA-004", "KLA-005", "KLA-006", "KLA-007", "KLA-008", "KLA-009", "KLA-010"}
    assert expected.issubset(bad_ids), f"Missing rules: {expected - bad_ids}"
    assert len(f_good) == 0, f"Hardened config had findings: {f_good}"
    assert any(f.rule_id == "KLA-005" for f in f_edge), "Malformed DB_URL should trigger KLA-005"
    return True, f"PASS (insecure={len(f_bad)} findings, hardened=0, edge_malformed_handled=1)"


def main() -> int:
    ap = argparse.ArgumentParser(description="Keila Newsletter .env Security Auditor")
    ap.add_argument("config_path", nargs="?", help="Path to Keila .env file")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()

    if args.self_test:
        ok, msg = run_self_test()
        print(msg)
        return 0 if ok else 1
    if not args.config_path:
        ap.error("Provide config_path or --self-test")

    findings = audit_config(parse_env_text(Path(args.config_path).read_text(encoding="utf-8")))
    report = summarize(findings)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Keila Security Score: {report['security_score']}/100 ({report['total_findings']} findings)")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message}\n  Fix: {f.remediation}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
