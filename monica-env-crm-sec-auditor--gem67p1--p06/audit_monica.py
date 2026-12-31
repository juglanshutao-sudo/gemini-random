#!/usr/bin/env python3
"""
Monica Personal CRM .env Security Auditor (monica-env-crm-sec-auditor--gem67p1--p06)
Audits Laravel-based Monica CRM `.env` configurations for debug exposure,
weak/default APP_KEY & HASH_SALT, open signup, insecure HTTP/cookies,
wildcard trusted proxies, remote DB TLS gaps, and public statistics leaks.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


def parse_dotenv(text: str) -> Dict[str, str]:
    """Parse .env files supporting `export KEY=VAL`, escaped quotes, and trailing ` #` comments."""
    cfg: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        key, rhs = line.split("=", 1)
        key = key.strip()
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key):
            continue
        rhs = rhs.strip()
        if rhs and rhs[0] in ("'", '"'):
            q = rhs[0]
            buf: List[str] = []
            i = 1
            while i < len(rhs):
                ch = rhs[i]
                if ch == "\\" and i + 1 < len(rhs):
                    buf.append(rhs[i + 1])
                    i += 2
                    continue
                if ch == q:
                    break
                buf.append(ch)
                i += 1
            val = "".join(buf)
        else:
            val = re.split(r"\s+#", rhs, maxsplit=1)[0].strip()
        cfg[key] = val
    return cfg


def _is_truthy(val: Optional[str]) -> bool:
    return (val or "").strip().lower() in ("true", "1", "yes", "on")


def _is_falsy(val: Optional[str]) -> bool:
    return (val or "").strip().lower() in ("false", "0", "no", "off")


def _is_local_host(host: Optional[str]) -> bool:
    if not host:
        return True
    h = host.strip().lower().strip("[]")
    return h in ("localhost", "127.0.0.1", "::1", "db", "mysql", "mariadb", "postgres") or h.endswith(".local")


def _valid_app_key(app_key: str) -> bool:
    if not app_key or "changeme" in app_key.lower() or "some-random" in app_key.lower():
        return False
    if app_key.startswith("base64:"):
        try:
            raw = base64.b64decode(app_key[7:], validate=True)
            return len(raw) >= 32 and len(set(raw)) >= 8
        except Exception:
            return False
    return len(app_key) >= 32 and len(set(app_key)) >= 10


def audit_config(cfg: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # MONICA-001: APP_DEBUG enabled
    if _is_truthy(cfg.get("APP_DEBUG")):
        findings.append(
            Finding(
                rule_id="MONICA-001",
                severity="CRITICAL",
                key="APP_DEBUG",
                message="APP_DEBUG=true exposes Laravel Ignition/Whoops stack traces, DB credentials, and environment variables on errors.",
                remediation="Set APP_DEBUG=false in production.",
            )
        )

    # MONICA-002: Missing, default, or weak APP_KEY
    app_key = cfg.get("APP_KEY", "").strip()
    if not _valid_app_key(app_key):
        findings.append(
            Finding(
                rule_id="MONICA-002",
                severity="CRITICAL",
                key="APP_KEY",
                message="APP_KEY is missing, uses a default placeholder, or has fewer than 32 random bytes, compromising session & cookie encryption.",
                remediation="Generate a fresh 256-bit key with `php artisan key:generate` (format: base64:<44 chars>).",
            )
        )

    # MONICA-003: Non-production APP_ENV
    app_env = cfg.get("APP_ENV", "production").strip().lower()
    if app_env != "production":
        findings.append(
            Finding(
                rule_id="MONICA-003",
                severity="HIGH",
                key="APP_ENV",
                message=f"APP_ENV is '{app_env}' instead of 'production', weakening caching and security defaults.",
                remediation="Set APP_ENV=production.",
            )
        )

    # MONICA-004: Plaintext HTTP APP_URL
    app_url = cfg.get("APP_URL", "").strip()
    if app_url:
        try:
            parsed = urlparse(app_url)
            if parsed.scheme.lower() == "http" and not _is_local_host(parsed.hostname):
                findings.append(
                    Finding(
                        rule_id="MONICA-004",
                        severity="HIGH",
                        key="APP_URL",
                        message=f"APP_URL '{app_url}' uses plaintext HTTP on a non-local host, exposing personal CRM data in transit.",
                        remediation="Serve Monica over HTTPS and set APP_URL=https://... with APP_FORCE_URL=true.",
                    )
                )
        except ValueError:
            findings.append(
                Finding(
                    rule_id="MONICA-004",
                    severity="MEDIUM",
                    key="APP_URL",
                    message=f"APP_URL '{app_url}' is malformed.",
                    remediation="Set APP_URL to a valid HTTPS origin.",
                )
            )

    # MONICA-005: Open public signup
    if _is_falsy(cfg.get("APP_DISABLE_SIGNUP")):
        findings.append(
            Finding(
                rule_id="MONICA-005",
                severity="HIGH",
                key="APP_DISABLE_SIGNUP",
                message="APP_DISABLE_SIGNUP=false allows arbitrary internet users to register accounts on your personal CRM.",
                remediation="Set APP_DISABLE_SIGNUP=true after creating your owner account.",
            )
        )

    # MONICA-006: Weak DB_PASSWORD or remote DB without TLS
    db_pw = cfg.get("DB_PASSWORD", "").strip()
    db_host = cfg.get("DB_HOST", "127.0.0.1").strip()
    weak_pws = {"", "secret", "password", "monica", "homestead", "root", "changeme"}
    if db_pw.lower() in weak_pws or len(db_pw) < 12:
        findings.append(
            Finding(
                rule_id="MONICA-006",
                severity="HIGH",
                key="DB_PASSWORD",
                message="DB_PASSWORD is empty, uses a default/common value, or is shorter than 12 characters.",
                remediation="Rotate DB_PASSWORD to a >=16-character randomly generated secret.",
            )
        )
    if not _is_local_host(db_host):
        sslmode = cfg.get("DB_SSLMODE", "").strip().lower()
        ssl_ca = cfg.get("MYSQL_ATTR_SSL_CA", "").strip()
        if sslmode == "disable" or (not ssl_ca and sslmode not in ("require", "verify-ca", "verify-full")):
            findings.append(
                Finding(
                    rule_id="MONICA-006B",
                    severity="HIGH",
                    key="DB_HOST",
                    message=f"Remote DB_HOST '{db_host}' lacks strict TLS enforcement (MYSQL_ATTR_SSL_CA or DB_SSLMODE=require/verify-full).",
                    remediation="Configure MYSQL_ATTR_SSL_CA or DB_SSLMODE=verify-full for remote database connections.",
                )
            )

    # MONICA-007: Insecure session cookie attributes
    bad_cookie_keys = [
        k for k in ("SESSION_SECURE_COOKIE", "SESSION_HTTP_ONLY") if _is_falsy(cfg.get(k))
    ]
    if bad_cookie_keys:
        findings.append(
            Finding(
                rule_id="MONICA-007",
                severity="MEDIUM",
                key=", ".join(bad_cookie_keys),
                message=f"Session cookie hardening is weakened ({', '.join(f'{k}=false' for k in bad_cookie_keys)}).",
                remediation="Set SESSION_SECURE_COOKIE=true and SESSION_HTTP_ONLY=true.",
            )
        )

    # MONICA-008: Wildcard trusted proxies
    proxies = cfg.get("APP_TRUSTED_PROXIES", "").strip()
    proxy_tokens = [p.strip() for p in proxies.split(",") if p.strip()]
    if any(t in ("*", "0.0.0.0/0", "::/0", "**") for t in proxy_tokens):
        findings.append(
            Finding(
                rule_id="MONICA-008",
                severity="MEDIUM",
                key="APP_TRUSTED_PROXIES",
                message=f"APP_TRUSTED_PROXIES='{proxies}' trusts X-Forwarded-* headers from any client IP, enabling IP/proto spoofing.",
                remediation="Restrict APP_TRUSTED_PROXIES to the exact CIDR/IP of your reverse proxy.",
            )
        )

    # MONICA-009: Unencrypted remote SMTP
    mailer = cfg.get("MAIL_MAILER", cfg.get("MAIL_DRIVER", "")).strip().lower()
    mail_host = cfg.get("MAIL_HOST", "").strip()
    mail_enc = cfg.get("MAIL_ENCRYPTION", "").strip().lower()
    if mailer == "smtp" and mail_host and not _is_local_host(mail_host) and mail_enc not in ("tls", "ssl", "starttls"):
        findings.append(
            Finding(
                rule_id="MONICA-009",
                severity="MEDIUM",
                key="MAIL_ENCRYPTION",
                message=f"Remote SMTP host '{mail_host}' has no MAIL_ENCRYPTION configured, risking plaintext credential transmission.",
                remediation="Set MAIL_ENCRYPTION=tls (STARTTLS on 587) or ssl (SMTPS on 465).",
            )
        )

    # MONICA-010: Public statistics API exposed
    if _is_truthy(cfg.get("ALLOW_STATISTICS_THROUGH_PUBLIC_API_ACCESS")):
        findings.append(
            Finding(
                rule_id="MONICA-010",
                severity="MEDIUM",
                key="ALLOW_STATISTICS_THROUGH_PUBLIC_API_ACCESS",
                message="Public statistics API is enabled, leaking user/contact counts without authentication.",
                remediation="Set ALLOW_STATISTICS_THROUGH_PUBLIC_API_ACCESS=false.",
            )
        )

    # MONICA-011: Default or short HASH_SALT
    hash_salt = cfg.get("HASH_SALT", "").strip()
    if hash_salt and ("changeme" in hash_salt.lower() or len(hash_salt) < 16):
        findings.append(
            Finding(
                rule_id="MONICA-011",
                severity="LOW",
                key="HASH_SALT",
                message="HASH_SALT uses a default placeholder or is shorter than 16 characters, weakening public ID obfuscation.",
                remediation="Set HASH_SALT to a unique >=24-character random string.",
            )
        )

    return findings


def compute_score(findings: List[Finding]) -> Tuple[int, str]:
    penalties = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 7, "LOW": 3}
    score = max(0, 100 - sum(penalties.get(f.severity, 5) for f in findings))
    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 55 else "D" if score >= 35 else "F"
    return score, grade


def run_self_test() -> int:
    insecure_env = """
    export APP_ENV=local # dev env
    APP_DEBUG=true
    APP_KEY="ChangeMeBy32CharactersLengthKey!"
    APP_URL=http://crm.example.org
    APP_DISABLE_SIGNUP=false
    DB_HOST=db.remote.example.org
    DB_PASSWORD=secret
    SESSION_SECURE_COOKIE=false
    APP_TRUSTED_PROXIES=*
    MAIL_MAILER=smtp
    MAIL_HOST=smtp.example.org
    MAIL_ENCRYPTION=null
    ALLOW_STATISTICS_THROUGH_PUBLIC_API_ACCESS=true
    HASH_SALT="ChangeMeBy20+KeyLength"
    """
    f_bad = audit_config(parse_dotenv(insecure_env))
    ids = {f.rule_id for f in f_bad}
    expected = {
        "MONICA-001", "MONICA-002", "MONICA-003", "MONICA-004", "MONICA-005",
        "MONICA-006", "MONICA-006B", "MONICA-007", "MONICA-008", "MONICA-009",
        "MONICA-010", "MONICA-011",
    }
    assert expected == ids, f"Diff: missing={expected - ids}, extra={ids - expected}"

    good_key = "base64:" + base64.b64encode(bytes(range(32))).decode("ascii")
    hardened_env = f"""
    APP_ENV=production
    APP_DEBUG=false
    APP_KEY="{good_key}"
    APP_URL=https://crm.example.org
    APP_DISABLE_SIGNUP=true
    DB_HOST=db.remote.example.org
    DB_PASSWORD="R4nd0m!Str0ngDbP@ssw0rd99"
    DB_SSLMODE=verify-full
    SESSION_SECURE_COOKIE=true
    SESSION_HTTP_ONLY=true
    APP_TRUSTED_PROXIES=10.0.0.2/32
    MAIL_MAILER=smtp
    MAIL_HOST=smtp.example.org
    MAIL_ENCRYPTION=tls
    ALLOW_STATISTICS_THROUGH_PUBLIC_API_ACCESS=false
    HASH_SALT="x9K2mP7qR4vW8zB3nL6jT1yF"
    """
    f_good = audit_config(parse_dotenv(hardened_env))
    assert len(f_good) == 0, f"Hardened config flagged: {f_good}"

    print(f"SELF-TEST PASS: insecure={len(f_bad)} findings, hardened={len(f_good)}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Monica CRM .env security auditor")
    parser.add_argument("--env", type=Path, help="Path to Monica .env file")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()
    if not args.env:
        parser.error("Provide --env <path> or --self-test")

    cfg = parse_dotenv(args.env.read_text(encoding="utf-8", errors="replace"))
    findings = audit_config(cfg)
    score, grade = compute_score(findings)

    if args.format == "json":
        print(json.dumps({"score": score, "grade": grade, "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Monica CRM Security Audit — Score: {score}/100 (Grade {grade}) | Findings: {len(findings)}")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message}\n  -> Fix: {f.remediation}")

    if args.strict and any(f.severity in ("CRITICAL", "HIGH") for f in findings):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
