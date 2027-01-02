#!/usr/bin/env python3
"""
KitchenOwl Self-Hosted Recipe & Grocery Service .env Security Auditor
Batch 108 (20270102-gem-108f5) — P07
Audits KitchenOwl .env configuration files for JWT, OIDC, DB, SMTP, and registration security risks.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
TRUTHY = {"1", "true", "yes", "on"}
WEAK_SECRETS = {
    "please change",
    "please_change",
    "changeme",
    "secret",
    "kitchenowl",
    "password",
    "postgres",
    "admin",
    "123456",
    "jwt_secret",
}


def _is_truthy(val: str) -> bool:
    return val.strip().lower() in TRUTHY


def _is_local_host(host: str) -> bool:
    if not host:
        return False
    h = host.strip().lower().strip("[]")
    if h in {"localhost", "127.0.0.1", "::1", "db", "postgres", "mariadb", "mysql", "back", "front"}:
        return True
    try:
        ip = ipaddress.ip_address(h)
        return ip.is_loopback or ip.is_private
    except ValueError:
        return False


def _is_weak_secret(val: str, min_len: int = 12) -> bool:
    s = val.strip()
    if not s or len(s) < min_len:
        return True
    if s.lower() in WEAK_SECRETS:
        return True
    # Accept high-length random hex/base64url tokens (e.g., `openssl rand -hex 32`)
    if len(s) >= 32 and len(set(s)) >= 10:
        return False
    classes = sum(bool(re.search(pat, s)) for pat in (r"[a-z]", r"[A-Z]", r"[0-9]", r"[^a-zA-Z0-9]"))
    return classes < 3


def _strip_single_quotes(val: str) -> str:
    s = val.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in {"'", '"'}:
        return s[1:-1]
    # Strip unquoted inline comment (` # ...`)
    if " #" in s:
        s = s.split(" #", 1)[0].rstrip()
    return s


def parse_env_text(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        if s.lower().startswith("export "):
            s = s[7:].strip()
        k, v = s.split("=", 1)
        out[k.strip()] = _strip_single_quotes(v)
    return out


def _parse_url_strict(raw: str):
    u = raw.strip()
    if "://" not in u:
        u = "http://" + u
    return urlparse(u)


def _add(findings: list[dict[str, Any]], rule_id: str, severity: str, title: str, detail: str, remediation: str) -> None:
    findings.append(
        {
            "rule_id": rule_id,
            "severity": severity,
            "title": title,
            "detail": detail,
            "remediation": remediation,
        }
    )


def audit_env(env: dict[str, str]) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []

    # KO-001: JWT_SECRET_KEY
    jwt_key = env.get("JWT_SECRET_KEY", "").strip()
    if _is_weak_secret(jwt_key, min_len=32):
        _add(
            findings,
            "KO-001",
            "CRITICAL",
            "Weak, Default, or Missing JWT_SECRET_KEY",
            f"JWT_SECRET_KEY is missing, default ('please change'), or lacks entropy/length (len={len(jwt_key)}), allowing forged session tokens.",
            "Generate a random >= 32-byte hex/base64 secret (e.g. `openssl rand -hex 32`) for JWT_SECRET_KEY.",
        )

    # KO-002: Open registration without mandatory email verification
    open_reg = _is_truthy(env.get("OPEN_REGISTRATION", ""))
    email_mand = _is_truthy(env.get("EMAIL_MANDATORY", ""))
    if open_reg and not email_mand:
        _add(
            findings,
            "KO-002",
            "HIGH",
            "Unrestricted Open Registration Without Email Verification",
            "OPEN_REGISTRATION=true while EMAIL_MANDATORY is not enabled, allowing anonymous public account creation.",
            "Set OPEN_REGISTRATION=false for private family instances, or enable EMAIL_MANDATORY=true with SMTP.",
        )

    # KO-003: FRONT_URL HTTPS (catches scheme-less public URLs too)
    front_url = env.get("FRONT_URL", "").strip()
    if front_url:
        p = _parse_url_strict(front_url)
        if p.scheme.lower() != "https" and not _is_local_host(p.hostname or ""):
            _add(
                findings,
                "KO-003",
                "HIGH",
                "Non-HTTPS Public FRONT_URL",
                f"FRONT_URL '{front_url}' uses plaintext HTTP or omits HTTPS on a non-local domain, exposing JWT tokens and OIDC callbacks.",
                "Serve KitchenOwl over HTTPS and update FRONT_URL to https://...",
            )

    # KO-004: OIDC configuration
    oidc_issuer = env.get("OIDC_ISSUER", "").strip()
    oidc_secret = env.get("OIDC_CLIENT_SECRET", "").strip()
    if oidc_issuer:
        p_oidc = _parse_url_strict(oidc_issuer)
        if p_oidc.scheme.lower() != "https" and not _is_local_host(p_oidc.hostname or ""):
            _add(
                findings,
                "KO-004",
                "HIGH",
                "OIDC Issuer Configured Over Plaintext HTTP",
                f"OIDC_ISSUER '{oidc_issuer}' does not use HTTPS, violating OpenID Connect discovery security requirements.",
                "Use an HTTPS OIDC_ISSUER endpoint.",
            )
        if _is_weak_secret(oidc_secret, min_len=16):
            _add(
                findings,
                "KO-004",
                "HIGH",
                "Weak or Missing OIDC_CLIENT_SECRET",
                "OIDC_ISSUER is configured but OIDC_CLIENT_SECRET is missing or weak.",
                "Provision a high-entropy OIDC client secret from your identity provider.",
            )

    # KO-005: Database credentials (DB_DRIVER + DB_URI / SQLALCHEMY_DATABASE_URI)
    db_driver = env.get("DB_DRIVER", "sqlite").strip().lower()
    db_pw = env.get("DB_PASSWORD", "").strip()
    db_uri = (env.get("DB_URI") or env.get("SQLALCHEMY_DATABASE_URI") or "").strip()
    if db_driver in {"postgres", "postgresql", "mysql", "mariadb"}:
        if _is_weak_secret(db_pw, min_len=12):
            _add(
                findings,
                "KO-005",
                "HIGH",
                f"Weak or Missing {db_driver.upper()} Database Password",
                "DB_PASSWORD is missing, default, or fails complexity checks for networked database backend.",
                "Set a unique >= 16-char DB_PASSWORD and restrict DB port exposure to the internal Docker network.",
            )
    elif db_uri and not db_uri.lower().startswith("sqlite"):
        p_db = _parse_url_strict(db_uri)
        if _is_weak_secret(p_db.password or "", min_len=12):
            _add(
                findings,
                "KO-005",
                "HIGH",
                "Weak or Missing Database Password in DB_URI",
                "Networked database URI is missing a strong password.",
                "Use a strong >= 16-char password in DB_URI / SQLALCHEMY_DATABASE_URI.",
            )

    # KO-006: SMTP transport security
    smtp_host = env.get("SMTP_HOST", "").strip()
    if smtp_host:
        smtp_ssl = _is_truthy(env.get("SMTP_SSL", ""))
        smtp_tls = _is_truthy(env.get("SMTP_TLS", ""))
        if not smtp_ssl and not smtp_tls and not _is_local_host(smtp_host):
            _add(
                findings,
                "KO-006",
                "HIGH",
                "SMTP Configured Without SSL/TLS",
                f"SMTP_HOST '{smtp_host}' is configured with both SMTP_SSL and SMTP_TLS disabled.",
                "Enable SMTP_TLS=true (port 587) or SMTP_SSL=true (port 465).",
            )

    # KO-007: Debug mode / verbose logging
    for k in ("FLASK_DEBUG", "DEBUG"):
        if _is_truthy(env.get(k, "")):
            _add(
                findings,
                "KO-007",
                "HIGH",
                f"Debug Mode Enabled ({k})",
                f"{k} is enabled; Werkzeug debugger or verbose tracebacks can leak secrets or allow RCE.",
                f"Disable {k} (set to false) in production.",
            )
    if env.get("LOG_LEVEL", "").strip().upper() == "DEBUG":
        _add(
            findings,
            "KO-007",
            "MEDIUM",
            "Verbose DEBUG Logging Enabled",
            "LOG_LEVEL=DEBUG may record sensitive request parameters or token metadata.",
            "Set LOG_LEVEL=INFO or WARNING in production.",
        )

    # KO-008: Default admin password
    if env.get("DEFAULT_ADMIN_PASSWORD", "").strip() and _is_weak_secret(env["DEFAULT_ADMIN_PASSWORD"], min_len=12):
        _add(
            findings,
            "KO-008",
            "CRITICAL",
            "Weak DEFAULT_ADMIN_PASSWORD",
            "DEFAULT_ADMIN_PASSWORD is weak or default; initial admin bootstrap account is vulnerable.",
            "Use a strong bootstrap password and remove DEFAULT_ADMIN_PASSWORD after initial setup.",
        )

    penalty = sum(SEVERITY_PENALTY.get(f["severity"], 0) for f in findings)
    score = max(0, 100 - penalty)
    counts = {sev: sum(1 for f in findings if f["severity"] == sev) for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    return {
        "auditor": "kitchenowl-env-grocery-sec-auditor",
        "score": score,
        "status": "PASS" if score >= 85 and counts["CRITICAL"] == 0 and counts["HIGH"] == 0 else "FAIL",
        "counts": counts,
        "findings": findings,
    }


def run_self_test() -> None:
    bad = parse_env_text(
        """
        export JWT_SECRET_KEY="please change"
        OPEN_REGISTRATION=true # inline comment
        EMAIL_MANDATORY=false
        FRONT_URL=kitchen.example.com
        OIDC_ISSUER=http://auth.example.com/realms/home
        OIDC_CLIENT_SECRET=secret
        DB_DRIVER=mariadb
        DB_PASSWORD=kitchenowl
        SMTP_HOST=smtp.example.com
        SMTP_SSL=false
        SMTP_TLS=false
        FLASK_DEBUG=on
        LOG_LEVEL=DEBUG
        DEFAULT_ADMIN_PASSWORD=admin
        """
    )
    res_bad = audit_env(bad)
    ids_bad = {f["rule_id"] for f in res_bad["findings"]}
    expected = {"KO-001", "KO-002", "KO-003", "KO-004", "KO-005", "KO-006", "KO-007", "KO-008"}
    assert expected.issubset(ids_bad), f"Missing rules: {expected - ids_bad}"
    assert res_bad["status"] == "FAIL" and res_bad["score"] == 0

    # Verify `openssl rand -hex 32` style hex token passes KO-001
    good = parse_env_text(
        """
        JWT_SECRET_KEY=4f8a9c1e2b7d0365a4f9c8e1d2b30475689abcdef0123456789abcdef0123456
        OPEN_REGISTRATION=false
        EMAIL_MANDATORY=true
        FRONT_URL=https://kitchen.example.com
        OIDC_ISSUER=https://auth.example.com/realms/home
        OIDC_CLIENT_SECRET=K8#mN4$pQ7!rS2tU9vW1xY5zA3
        DB_DRIVER=postgres
        DB_PASSWORD=D4%bP9^wK2&mL7*qR5!xT3
        SMTP_HOST=smtp.example.com
        SMTP_TLS=true
        FLASK_DEBUG=false
        LOG_LEVEL=INFO
        """
    )
    res_good = audit_env(good)
    assert res_good["status"] == "PASS" and res_good["score"] == 100 and len(res_good["findings"]) == 0
    print(f"SELF_TEST_PASS: bad_findings={len(res_bad['findings'])}, bad_score={res_bad['score']}, good_score={res_good['score']}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit KitchenOwl .env file for security misconfigurations.")
    ap.add_argument("--env", type=Path, help="Path to KitchenOwl .env file")
    ap.add_argument("--json", action="store_true", dest="as_json", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-test suite")
    args = ap.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.env:
        ap.error("--env is required unless --self-test is passed")

    try:
        text = args.env.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading {args.env}: {exc}", file=sys.stderr)
        return 2

    env = parse_env_text(text)
    report = audit_env(env)
    if args.as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"[KitchenOwl Audit] Score: {report['score']}/100 ({report['status']}) | Counts: {report['counts']}")
        for f in report["findings"]:
            print(f" - [{f['severity']}] {f['rule_id']} {f['title']}: {f['detail']}")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
