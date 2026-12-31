#!/usr/bin/env python3
"""CommaFeed RSS Reader .env / Quarkus Config Security Auditor (P07 / gem75x9).

Audits CommaFeed environment variables (COMMEFEED_* / QUARKUS_*) for self-hosted
RSS reader deployments across 10 security controls: public URL HTTPS, open registration,
demo account, image proxy SSRF, DB credentials, password recovery/SMTP TLS,
HTTP CORS wildcard, and Swagger/DevUI exposure.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    recommendation: str


SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
WEAK_PASSWORDS = {"admin", "password", "commafeed", "changeme", "secret", "123456", "demo"}


def parse_env(text: str) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip().upper().replace(".", "_").replace("-", "_")
        v = v.strip()
        if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
            v = v[1:-1].replace('\\"', '"').replace("\\\\", "\\")
        elif len(v) >= 2 and v[0] == "'" and v[-1] == "'":
            v = v[1:-1]
        else:
            v = re.sub(r"\s+#.*$", "", v).strip()
        env[k] = v
    return env


def _is_true(val: Optional[str], default: bool = False) -> bool:
    if val is None or val == "":
        return default
    return val.strip().lower() in {"true", "1", "yes", "on"}


def audit_commafeed(text: str) -> Dict[str, Any]:
    env = parse_env(text)
    findings: List[Finding] = []

    # CF-001: COMMAFEED_PUBLIC_URL must use https
    pub_url = env.get("COMMAFEED_PUBLIC_URL", "")
    parsed_pub = urlparse(pub_url) if pub_url else None
    if not pub_url or not parsed_pub or parsed_pub.scheme != "https" or not parsed_pub.netloc:
        findings.append(
            Finding(
                "CF-001",
                "HIGH",
                "COMMAFEED_PUBLIC_URL",
                f"COMMAFEED_PUBLIC_URL ('{pub_url or 'unset'}') does not enforce HTTPS.",
                "Set COMMAFEED_PUBLIC_URL=https://rss.example.com behind a TLS reverse proxy.",
            )
        )

    # CF-002: COMMAFEED_USERS_ALLOW_REGISTRATIONS
    if _is_true(env.get("COMMAFEED_USERS_ALLOW_REGISTRATIONS"), False):
        findings.append(
            Finding(
                "CF-002",
                "HIGH",
                "COMMAFEED_USERS_ALLOW_REGISTRATIONS",
                "Open user registration is enabled, allowing unauthorized actors to abuse feed polling (SSRF/DoS).",
                "Set COMMAFEED_USERS_ALLOW_REGISTRATIONS=false for private self-hosted instances.",
            )
        )

    # CF-003: COMMAFEED_USERS_CREATE_DEMO_ACCOUNT
    if _is_true(env.get("COMMAFEED_USERS_CREATE_DEMO_ACCOUNT"), False):
        findings.append(
            Finding(
                "CF-003",
                "CRITICAL",
                "COMMAFEED_USERS_CREATE_DEMO_ACCOUNT",
                "Default demo account creation is enabled (demo/demo).",
                "Set COMMAFEED_USERS_CREATE_DEMO_ACCOUNT=false in production.",
            )
        )

    # CF-004: COMMAFEED_IMAGE_PROXY_ENABLED (SSRF surface)
    if _is_true(env.get("COMMAFEED_IMAGE_PROXY_ENABLED"), False):
        findings.append(
            Finding(
                "CF-004",
                "MEDIUM",
                "COMMAFEED_IMAGE_PROXY_ENABLED",
                "Built-in image proxy is enabled; ensure egress firewall blocks RFC1918/metadata IPs to prevent SSRF.",
                "Disable COMMAFEED_IMAGE_PROXY_ENABLED=false or enforce strict egress filtering.",
            )
        )

    # CF-005: QUARKUS_DATASOURCE_PASSWORD strength
    db_kind = env.get("QUARKUS_DATASOURCE_DB_KIND", "h2").lower()
    db_pass = env.get("QUARKUS_DATASOURCE_PASSWORD", "")
    if db_kind != "h2" and (len(db_pass) < 12 or db_pass.lower() in WEAK_PASSWORDS or len(set(db_pass)) < 6):
        findings.append(
            Finding(
                "CF-005",
                "CRITICAL",
                "QUARKUS_DATASOURCE_PASSWORD",
                f"External database ({db_kind}) password is missing, weak, or shorter than 12 characters.",
                "Use a random 20+ character database password via Docker secrets or protected .env.",
            )
        )

    # CF-006: QUARKUS_HTTP_CORS_ORIGINS wildcard
    cors_origins = env.get("QUARKUS_HTTP_CORS_ORIGINS", "")
    if "*" in cors_origins:
        findings.append(
            Finding(
                "CF-006",
                "HIGH",
                "QUARKUS_HTTP_CORS_ORIGINS",
                f"Wildcard CORS origin ('{cors_origins}') weakens cross-origin API isolation.",
                "Restrict QUARKUS_HTTP_CORS_ORIGINS to your exact HTTPS origin or disable CORS.",
            )
        )

    # CF-007: QUARKUS_SWAGGER_UI_ALWAYS_INCLUDE
    if _is_true(env.get("QUARKUS_SWAGGER_UI_ALWAYS_INCLUDE"), False):
        findings.append(
            Finding(
                "CF-007",
                "MEDIUM",
                "QUARKUS_SWAGGER_UI_ALWAYS_INCLUDE",
                "Swagger UI is exposed in production, expanding API reconnaissance surface.",
                "Set QUARKUS_SWAGGER_UI_ALWAYS_INCLUDE=false.",
            )
        )

    # CF-008: COMMAFEED_PASSWORD_RECOVERY_ENABLED without SMTP TLS
    if _is_true(env.get("COMMAFEED_PASSWORD_RECOVERY_ENABLED"), False):
        smtp_tls = env.get("QUARKUS_MAILER_START_TLS", "").upper()
        smtp_ssl = _is_true(env.get("QUARKUS_MAILER_SSL"), False)
        if smtp_tls != "REQUIRED" and not smtp_ssl:
            findings.append(
                Finding(
                    "CF-008",
                    "HIGH",
                    "QUARKUS_MAILER_START_TLS",
                    "Password recovery is enabled without mandatory SMTP TLS (START_TLS=REQUIRED or SSL=true).",
                    "Set QUARKUS_MAILER_START_TLS=REQUIRED or QUARKUS_MAILER_SSL=true.",
                )
            )

    # CF-009: QUARKUS_HTTP_AUTH_FORM_COOKIE_SAME_SITE
    same_site = env.get("QUARKUS_HTTP_AUTH_FORM_COOKIE_SAME_SITE", "").upper()
    if same_site and same_site not in {"STRICT", "LAX"}:
        findings.append(
            Finding(
                "CF-009",
                "MEDIUM",
                "QUARKUS_HTTP_AUTH_FORM_COOKIE_SAME_SITE",
                f"Session cookie SameSite is '{same_site}', increasing CSRF risk.",
                "Set QUARKUS_HTTP_AUTH_FORM_COOKIE_SAME_SITE=STRICT or LAX.",
            )
        )

    # CF-010: QUARKUS_LOG_LEVEL DEBUG/TRACE
    log_level = env.get("QUARKUS_LOG_LEVEL", "INFO").upper()
    if log_level in {"DEBUG", "TRACE", "ALL"}:
        findings.append(
            Finding(
                "CF-010",
                "LOW",
                "QUARKUS_LOG_LEVEL",
                f"QUARKUS_LOG_LEVEL={log_level} may log sensitive tokens or feed credentials.",
                "Use QUARKUS_LOG_LEVEL=INFO or WARN in production.",
            )
        )

    score = max(0, 100 - sum(SEVERITY_PENALTY[f.severity] for f in findings))
    return {
        "tool": "commafeed-env-rss-sec-auditor",
        "score": score,
        "findings_count": len(findings),
        "parsed_keys": sorted(env.keys()),
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> int:
    vulnerable = """
    COMMAFEED_PUBLIC_URL=http://rss.local
    COMMAFEED_USERS_ALLOW_REGISTRATIONS=true
    COMMAFEED_USERS_CREATE_DEMO_ACCOUNT=true
    COMMAFEED_IMAGE_PROXY_ENABLED=true
    QUARKUS_DATASOURCE_DB_KIND=postgresql
    QUARKUS_DATASOURCE_PASSWORD=commafeed
    QUARKUS_HTTP_CORS_ORIGINS=*
    QUARKUS_SWAGGER_UI_ALWAYS_INCLUDE=true
    COMMAFEED_PASSWORD_RECOVERY_ENABLED=true
    QUARKUS_MAILER_START_TLS=DISABLED
    QUARKUS_HTTP_AUTH_FORM_COOKIE_SAME_SITE=NONE
    QUARKUS_LOG_LEVEL=DEBUG
    """
    hardened = """
    COMMAFEED_PUBLIC_URL=https://rss.example.com
    COMMAFEED_USERS_ALLOW_REGISTRATIONS=false
    COMMAFEED_USERS_CREATE_DEMO_ACCOUNT=false
    COMMAFEED_IMAGE_PROXY_ENABLED=false
    QUARKUS_DATASOURCE_DB_KIND=postgresql
    QUARKUS_DATASOURCE_PASSWORD="C8#pQ3!mZ9@vL2$xR6%wK4"
    QUARKUS_HTTP_CORS_ORIGINS=https://rss.example.com
    QUARKUS_SWAGGER_UI_ALWAYS_INCLUDE=false
    COMMAFEED_PASSWORD_RECOVERY_ENABLED=true
    QUARKUS_MAILER_START_TLS=REQUIRED
    QUARKUS_HTTP_AUTH_FORM_COOKIE_SAME_SITE=STRICT
    QUARKUS_LOG_LEVEL=INFO
    """
    rv = audit_commafeed(vulnerable)
    rh = audit_commafeed(hardened)
    assert rv["findings_count"] == 10, f"Expected 10 findings, got {rv['findings_count']}"
    assert rv["score"] == 0, f"Expected score 0, got {rv['score']}"
    assert rh["findings_count"] == 0, f"Expected 0 findings, got {rh['findings']}"
    assert rh["score"] == 100, f"Expected score 100, got {rh['score']}"
    print(f"SELF-TEST PASS: vulnerable={rv['findings_count']} findings (score={rv['score']}), hardened={rh['findings_count']} findings (score={rh['score']})")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Audit CommaFeed .env security posture.")
    parser.add_argument("env_file", nargs="?", help="Path to CommaFeed .env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()
    if not args.env_file:
        parser.error("Provide a .env path or --self-test")

    text = Path(args.env_file).read_text(encoding="utf-8")
    report = audit_commafeed(text)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"CommaFeed Security Score: {report['score']}/100 ({report['findings_count']} findings)")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
    return 0 if report["findings_count"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
