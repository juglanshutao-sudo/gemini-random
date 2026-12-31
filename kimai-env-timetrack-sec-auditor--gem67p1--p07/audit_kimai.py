#!/usr/bin/env python3
"""
Kimai Time-Tracker .env Security Auditor (kimai-env-timetrack-sec-auditor--gem67p1--p07)
Audits Symfony-based Kimai `.env` / `.env.local` files for dev/profiler exposure,
weak APP_SECRET, insecure DATABASE_URL credentials/TLS, wildcard TRUSTED_PROXIES
and TRUSTED_HOSTS, unencrypted MAILER_DSN, permissive CORS, and leftover ADMINPASS.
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


def _is_local_host(host: Optional[str]) -> bool:
    if not host:
        return True
    h = host.strip().lower().strip("[]")
    return h in ("localhost", "127.0.0.1", "::1", "sqldb", "mysql", "mariadb", "postgres") or h.endswith(".local")


def audit_config(cfg: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # KIMAI-001: APP_ENV=dev or APP_DEBUG enabled
    app_env = cfg.get("APP_ENV", "prod").strip().lower()
    if app_env in ("dev", "test") or _is_truthy(cfg.get("APP_DEBUG")):
        findings.append(
            Finding(
                rule_id="KIMAI-001",
                severity="CRITICAL",
                key="APP_ENV",
                message=f"APP_ENV='{app_env}' / APP_DEBUG='{cfg.get('APP_DEBUG', '')}' enables Symfony Web Profiler & debug stack traces.",
                remediation="Set APP_ENV=prod and APP_DEBUG=0 in production.",
            )
        )

    # KIMAI-002: Missing, default, or weak APP_SECRET
    secret = cfg.get("APP_SECRET", "").strip()
    default_secrets = {
        "",
        "change_this_to_something_unique",
        "575f398a09346f092751487725420312",
        "secret",
        "changeme",
    }
    if secret.lower() in default_secrets or len(secret) < 32 or len(set(secret)) < 10:
        findings.append(
            Finding(
                rule_id="KIMAI-002",
                severity="CRITICAL",
                key="APP_SECRET",
                message="APP_SECRET is missing, default, or low-entropy (<32 chars), weakening CSRF tokens and signed cookies.",
                remediation="Generate a 32+ byte random hex secret (e.g., `openssl rand -hex 32`).",
            )
        )

    # KIMAI-003: DATABASE_URL weak password or remote DB without strict TLS
    db_url = cfg.get("DATABASE_URL", "").strip()
    if db_url:
        try:
            u = urlparse(db_url)
            pw = u.password or ""
            weak_pws = {"", "kimai", "password", "root", "secret", "kimaiuser", "changeme"}
            if u.scheme.split("+")[0].lower() != "sqlite":
                if pw.lower() in weak_pws or len(pw) < 12:
                    findings.append(
                        Finding(
                            rule_id="KIMAI-003",
                            severity="CRITICAL",
                            key="DATABASE_URL",
                            message="DATABASE_URL contains an empty, default, or short (<12 chars) database password.",
                            remediation="Use a >=16-character random database password and restrict DB user privileges.",
                        )
                    )
                if not _is_local_host(u.hostname):
                    qs = {k.lower(): [v.lower() for v in vs] for k, vs in parse_qs(u.query).items()}
                    sslmodes = qs.get("sslmode") or [""]
                    has_ca = bool(qs.get("sslca") or qs.get("sslrootcert"))
                    if any(m == "disable" for m in sslmodes) or (not has_ca and not all(m in ("require", "verify-ca", "verify-full") for m in sslmodes)):
                        findings.append(
                            Finding(
                                rule_id="KIMAI-003B",
                                severity="HIGH",
                                key="DATABASE_URL",
                                message=f"Remote database host '{u.hostname}' in DATABASE_URL lacks strict TLS (sslmode=disable or omitted strict sslmode/sslca).",
                                remediation="Append `?sslmode=verify-full` (PostgreSQL) or configure `sslca` / TLS options for remote MySQL/MariaDB.",
                            )
                        )
        except ValueError:
            findings.append(
                Finding(
                    rule_id="KIMAI-003",
                    severity="MEDIUM",
                    key="DATABASE_URL",
                    message="DATABASE_URL is malformed and could not be parsed.",
                    remediation="Provide a valid RFC 3986 database DSN.",
                )
            )

    # KIMAI-004: Wildcard TRUSTED_PROXIES
    proxies = cfg.get("TRUSTED_PROXIES", "").strip()
    proxy_tokens = [p.strip() for p in proxies.split(",") if p.strip()]
    if any(t in ("*", "0.0.0.0/0", "::/0", "REMOTE_ADDR") for t in proxy_tokens):
        findings.append(
            Finding(
                rule_id="KIMAI-004",
                severity="HIGH",
                key="TRUSTED_PROXIES",
                message=f"TRUSTED_PROXIES='{proxies}' trusts X-Forwarded-* headers from arbitrary callers, enabling IP/host spoofing.",
                remediation="Set TRUSTED_PROXIES to the exact IP or CIDR of your reverse proxy (e.g., 10.0.0.5/32).",
            )
        )

    # KIMAI-005: Missing or wildcard TRUSTED_HOSTS
    hosts = cfg.get("TRUSTED_HOSTS", "").strip()
    if not hosts or hosts in (".*", "^.*$", "*"):
        findings.append(
            Finding(
                rule_id="KIMAI-005",
                severity="HIGH",
                key="TRUSTED_HOSTS",
                message="TRUSTED_HOSTS is unset or wildcarded, exposing password-reset links and absolute URLs to Host header injection.",
                remediation="Set TRUSTED_HOSTS to an anchored regex matching your domain (e.g., '^timetrack\\.example\\.com$').",
            )
        )

    # KIMAI-006: Insecure MAILER_DSN
    mailer = cfg.get("MAILER_DSN", "").strip()
    if mailer and not mailer.startswith("null://"):
        try:
            mu = urlparse(mailer)
            mqs = {k.lower(): [v.lower() for v in vs] for k, vs in parse_qs(mu.query).items()}
            verify_peer = (mqs.get("verify_peer") or ["1"])[0]
            if verify_peer in ("0", "false"):
                findings.append(
                    Finding(
                        rule_id="KIMAI-006",
                        severity="HIGH",
                        key="MAILER_DSN",
                        message="MAILER_DSN disables TLS certificate verification (verify_peer=0), permitting SMTP MitM attacks.",
                        remediation="Remove verify_peer=0 and validate the SMTP server certificate.",
                    )
                )
            elif mu.scheme.lower() == "smtp" and not _is_local_host(mu.hostname):
                findings.append(
                    Finding(
                        rule_id="KIMAI-006",
                        severity="MEDIUM",
                        key="MAILER_DSN",
                        message=f"MAILER_DSN uses plaintext smtp:// (port {mu.port or 25}) to remote host '{mu.hostname}'.",
                        remediation="Use smtps:// (TLS on port 465) or enforce STARTTLS with certificate verification.",
                    )
                )
        except ValueError:
            findings.append(
                Finding(
                    rule_id="KIMAI-006",
                    severity="MEDIUM",
                    key="MAILER_DSN",
                    message="MAILER_DSN is malformed.",
                    remediation="Provide a valid Symfony Mailer DSN.",
                )
            )

    # KIMAI-007: Permissive CORS_ALLOW_ORIGIN
    cors = cfg.get("CORS_ALLOW_ORIGIN", "").strip()
    if cors in ("*", "^.*$", "^https?://.*$"):
        findings.append(
            Finding(
                rule_id="KIMAI-007",
                severity="MEDIUM",
                key="CORS_ALLOW_ORIGIN",
                message=f"CORS_ALLOW_ORIGIN='{cors}' allows cross-origin API calls from any website.",
                remediation="Restrict CORS_ALLOW_ORIGIN to specific trusted frontend origins.",
            )
        )

    # KIMAI-008: Weak cookie attributes
    bad_cookie_keys = []
    if cfg.get("COOKIE_SAMESITE", "").strip().lower() == "none":
        bad_cookie_keys.append("COOKIE_SAMESITE")
    if cfg.get("SESSION_COOKIE_SECURE", "").strip().lower() in ("false", "0"):
        bad_cookie_keys.append("SESSION_COOKIE_SECURE")
    if bad_cookie_keys:
        findings.append(
            Finding(
                rule_id="KIMAI-008",
                severity="MEDIUM",
                key=", ".join(bad_cookie_keys),
                message=f"Session cookies are weakened ({', '.join(bad_cookie_keys)}).",
                remediation="Set COOKIE_SAMESITE=lax (or strict) and SESSION_COOKIE_SECURE=true.",
            )
        )

    # KIMAI-009: Leftover Docker bootstrap ADMINPASS in .env
    if cfg.get("ADMINPASS", "").strip():
        findings.append(
            Finding(
                rule_id="KIMAI-009",
                severity="MEDIUM",
                key="ADMINPASS",
                message="ADMINPASS is persisted in .env after initial setup, exposing the super-admin password in plaintext.",
                remediation="Remove ADMINPASS and ADMINMAIL from .env once the initial admin account is created.",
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
    export APP_ENV=dev # debug mode
    APP_DEBUG=1
    APP_SECRET=change_this_to_something_unique
    DATABASE_URL="mysql://kimai:kimai@db.remote.example.com:3306/kimai?charset=utf8mb4"
    TRUSTED_PROXIES=*
    TRUSTED_HOSTS=.*
    MAILER_DSN="smtp://user:pass@smtp.example.com:587?verify_peer=0"
    CORS_ALLOW_ORIGIN=*
    COOKIE_SAMESITE=none
    ADMINPASS="SuperAdmin123!"
    """
    f_bad = audit_config(parse_dotenv(insecure_env))
    ids = {f.rule_id for f in f_bad}
    expected = {
        "KIMAI-001", "KIMAI-002", "KIMAI-003", "KIMAI-003B",
        "KIMAI-004", "KIMAI-005", "KIMAI-006", "KIMAI-007",
        "KIMAI-008", "KIMAI-009",
    }
    assert expected == ids, f"Diff: missing={expected - ids}, extra={ids - expected}"

    hardened_env = """
    APP_ENV=prod
    APP_DEBUG=0
    APP_SECRET=9f3a8c1e4b7d2056a1f9c3e8b4d70251a6c9e2f4b8d10357
    DATABASE_URL="postgresql://kimai_app:R4nd0m!Str0ngP@ss99@db.remote.example.com:5432/kimai?sslmode=verify-full"
    TRUSTED_PROXIES=10.0.1.4/32
    TRUSTED_HOSTS=^timetrack\\.example\\.com$
    MAILER_DSN="smtps://mailer:Str0ngM@ilPass99@smtp.example.com:465"
    CORS_ALLOW_ORIGIN=^https://timetrack\\.example\\.com$
    COOKIE_SAMESITE=lax
    SESSION_COOKIE_SECURE=true
    """
    f_good = audit_config(parse_dotenv(hardened_env))
    assert len(f_good) == 0, f"Hardened config flagged: {f_good}"

    print(f"SELF-TEST PASS: insecure={len(f_bad)} findings, hardened={len(f_good)}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Kimai Time-Tracker .env security auditor")
    parser.add_argument("--env", type=Path, help="Path to Kimai .env or .env.local")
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
        print(f"Kimai Security Audit — Score: {score}/100 (Grade {grade}) | Findings: {len(findings)}")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message}\n  -> Fix: {f.remediation}")

    if args.strict and any(f.severity in ("CRITICAL", "HIGH") for f in findings):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
