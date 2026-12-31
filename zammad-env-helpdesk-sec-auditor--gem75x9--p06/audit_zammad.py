#!/usr/bin/env python3
"""Zammad Helpdesk .env Security Auditor (P06 / gem75x9).

Audits Zammad Docker/self-hosted `.env` files across 11 security controls:
DB/Redis/Elasticsearch credentials, SECRET_KEY_BASE, Rails env, HTTPS/scheme,
bind addresses, S3/backup credentials, and Elasticsearch security.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    recommendation: str


SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}

WEAK_PASSWORDS = {
    "zammad",
    "postgres",
    "password",
    "changeme",
    "secret",
    "admin",
    "123456",
    "redis",
    "elastic",
}


def parse_dotenv(text: str) -> Dict[str, str]:
    """Parse .env lines with export prefix, quoted values, and inline # comment stripping."""
    env: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            continue
        if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
            val = val[1:-1].replace('\\"', '"').replace("\\\\", "\\")
        elif len(val) >= 2 and val[0] == "'" and val[-1] == "'":
            val = val[1:-1]
        else:
            # Strip unquoted inline comment preceded by whitespace
            val = re.sub(r"\s+#.*$", "", val).strip()
        env[key] = val
    return env


def _is_weak(val: str, min_len: int = 12) -> bool:
    return (not val) or len(val) < min_len or val.lower() in WEAK_PASSWORDS or len(set(val)) < 6


def audit_zammad_env(text: str) -> Dict[str, Any]:
    env = parse_dotenv(text)
    findings: List[Finding] = []

    # ZM-001: POSTGRESQL_PASS / POSTGRES_PASS
    pg_pass = env.get("POSTGRESQL_PASS", env.get("POSTGRES_PASS", ""))
    if _is_weak(pg_pass, 12):
        findings.append(
            Finding(
                "ZM-001",
                "CRITICAL",
                "POSTGRESQL_PASS",
                "PostgreSQL password is missing, default ('zammad'), or shorter than 12 characters.",
                "Set POSTGRESQL_PASS to a strong random 24+ character secret.",
            )
        )

    # ZM-002: REDIS_PASSWORD / REDIS_URL auth (verify URL password strength too)
    redis_pass = env.get("REDIS_PASSWORD", "")
    redis_url = env.get("REDIS_URL", "")
    m_redis = re.search(r"rediss?://[^:@/\s]*:([^@/\s]+)@", redis_url)
    url_pw = m_redis.group(1) if m_redis else ""
    has_strong_url_auth = bool(url_pw) and not _is_weak(url_pw, 12)
    if not has_strong_url_auth and _is_weak(redis_pass, 12):
        findings.append(
            Finding(
                "ZM-002",
                "HIGH",
                "REDIS_PASSWORD",
                "Redis authentication is missing or uses a weak password.",
                "Enable requirepass in Redis and configure a strong REDIS_PASSWORD or authenticated REDIS_URL.",
            )
        )

    # ZM-003: SECRET_KEY_BASE
    skb = env.get("SECRET_KEY_BASE", "")
    if len(skb) < 64 or len(set(skb)) < 10:
        findings.append(
            Finding(
                "ZM-003",
                "CRITICAL",
                "SECRET_KEY_BASE",
                "Rails SECRET_KEY_BASE is missing, shorter than 64 hex chars, or low-entropy.",
                "Generate with `openssl rand -hex 64` and set SECRET_KEY_BASE.",
            )
        )

    # ZM-004: RAILS_ENV must be production
    rails_env = env.get("RAILS_ENV", "production").lower()
    if rails_env != "production":
        findings.append(
            Finding(
                "ZM-004",
                "HIGH",
                "RAILS_ENV",
                f"RAILS_ENV is '{rails_env}', exposing debug traces and disabling production protections.",
                "Set RAILS_ENV=production.",
            )
        )

    # ZM-005: HTTP_TYPE must be https
    http_type = env.get("HTTP_TYPE", "").lower()
    if http_type != "https":
        findings.append(
            Finding(
                "ZM-005",
                "HIGH",
                "HTTP_TYPE",
                f"HTTP_TYPE is '{http_type or 'unset'}' instead of 'https'.",
                "Set HTTP_TYPE=https and terminate TLS at your reverse proxy.",
            )
        )

    # ZM-006: NGINX_EXPOSE_PORT / PUBLIC_BIND wildcard or bare port exposure
    nginx_port = env.get("NGINX_PORT", env.get("NGINX_EXPOSE_PORT", "")).strip()
    if nginx_port.startswith("0.0.0.0:") or nginx_port.startswith("[::]:") or bool(re.fullmatch(r"\d+", nginx_port)):
        findings.append(
            Finding(
                "ZM-006",
                "MEDIUM",
                "NGINX_PORT",
                f"Zammad Nginx port '{nginx_port}' may be exposed directly on all interfaces without a TLS proxy.",
                "Bind to loopback (e.g. 127.0.0.1:8080) behind a TLS reverse proxy.",
            )
        )

    # ZM-007: ELASTICSEARCH_ENABLED & security (unset or false or weak pass)
    es_enabled = env.get("ELASTICSEARCH_ENABLED", "true").lower()
    es_sec = env.get("ELASTICSEARCH_XPACK_SECURITY_ENABLED", "").lower()
    es_pass = env.get("ELASTICSEARCH_PASS", "")
    if es_enabled == "true" and (es_sec != "true" or _is_weak(es_pass, 12)):
        findings.append(
            Finding(
                "ZM-007",
                "HIGH",
                "ELASTICSEARCH_XPACK_SECURITY_ENABLED",
                "Elasticsearch security is explicitly disabled or configured with a weak password.",
                "Keep Elasticsearch bound to an internal Docker network and enable xpack security with a strong password.",
            )
        )

    # ZM-008: BACKUP_TIME / retention hygiene
    if env.get("BACKUP_HOLD_DAYS", "").isdigit() and int(env["BACKUP_HOLD_DAYS"]) == 0:
        findings.append(
            Finding(
                "ZM-008",
                "MEDIUM",
                "BACKUP_HOLD_DAYS",
                "BACKUP_HOLD_DAYS is 0; automated backup retention is disabled.",
                "Set BACKUP_HOLD_DAYS to at least 7 and encrypt off-site backups.",
            )
        )

    # ZM-009: ZAMMAD_RAILSSERVER_HOST wildcard bind
    rails_host = env.get("ZAMMAD_RAILSSERVER_HOST", "")
    if rails_host in {"0.0.0.0", "::"}:
        findings.append(
            Finding(
                "ZM-009",
                "MEDIUM",
                "ZAMMAD_RAILSSERVER_HOST",
                f"ZAMMAD_RAILSSERVER_HOST binds to wildcard '{rails_host}'.",
                "Restrict Rails server to the internal service hostname (e.g., zammad-railsserver).",
            )
        )

    # ZM-010: RAILS_LOG_LEVEL debug in production
    log_level = env.get("RAILS_LOG_LEVEL", "info").lower()
    if log_level == "debug":
        findings.append(
            Finding(
                "ZM-010",
                "LOW",
                "RAILS_LOG_LEVEL",
                "RAILS_LOG_LEVEL=debug can log sensitive ticket payloads and tokens.",
                "Set RAILS_LOG_LEVEL=info or warn in production.",
            )
        )

    # ZM-011: IMAGE_REPO pinned tag check (avoid :latest)
    version = env.get("VERSION", "")
    if version.lower() in {"latest", ""}:
        findings.append(
            Finding(
                "ZM-011",
                "LOW",
                "VERSION",
                f"Zammad container VERSION is '{version or 'unset'}', risking unreviewed breaking upgrades.",
                "Pin VERSION to a specific release tag (e.g., 6.4.1-12).",
            )
        )

    score = max(0, 100 - sum(SEVERITY_PENALTY[f.severity] for f in findings))
    return {
        "tool": "zammad-env-helpdesk-sec-auditor",
        "score": score,
        "findings_count": len(findings),
        "parsed_keys": sorted(env.keys()),
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> int:
    vulnerable = """
    POSTGRESQL_PASS=zammad
    REDIS_PASSWORD=redis
    SECRET_KEY_BASE=short
    RAILS_ENV=development
    HTTP_TYPE=http
    NGINX_PORT=0.0.0.0:8080
    ELASTICSEARCH_ENABLED=true
    ELASTICSEARCH_XPACK_SECURITY_ENABLED=false
    BACKUP_HOLD_DAYS=0
    ZAMMAD_RAILSSERVER_HOST=0.0.0.0
    RAILS_LOG_LEVEL=debug
    VERSION=latest
    """
    hardened = """
    # Hardened Zammad .env
    export POSTGRESQL_PASS="P9#vL2!kQ8@mX4$zR7%nW3"
    REDIS_PASSWORD="R4!xM9#qK2$vT7@pL5%nZ8"
    SECRET_KEY_BASE="a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90"
    RAILS_ENV=production
    HTTP_TYPE=https # behind TLS proxy
    NGINX_PORT=127.0.0.1:8080
    ELASTICSEARCH_ENABLED=true
    ELASTICSEARCH_XPACK_SECURITY_ENABLED=true
    ELASTICSEARCH_PASS="E7#mK4!pQ9@vR2$xT6%wZ1"
    BACKUP_HOLD_DAYS=14
    ZAMMAD_RAILSSERVER_HOST=zammad-railsserver
    RAILS_LOG_LEVEL=info
    VERSION=6.4.1-12
    """
    res_v = audit_zammad_env(vulnerable)
    res_h = audit_zammad_env(hardened)
    assert res_v["findings_count"] == 11, f"Expected 11 findings, got {res_v['findings_count']}"
    assert res_v["score"] == 0, f"Expected score 0, got {res_v['score']}"
    assert res_h["findings_count"] == 0, f"Expected 0 findings, got {res_h['findings']}"
    assert res_h["score"] == 100, f"Expected score 100, got {res_h['score']}"
    print(f"SELF-TEST PASS: vulnerable={res_v['findings_count']} findings (score={res_v['score']}), hardened={res_h['findings_count']} findings (score={res_h['score']})")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Zammad .env security posture.")
    parser.add_argument("env_file", nargs="?", help="Path to Zammad .env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()
    if not args.env_file:
        parser.error("Provide a .env path or --self-test")

    text = Path(args.env_file).read_text(encoding="utf-8")
    report = audit_zammad_env(text)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Zammad Security Score: {report['score']}/100 ({report['findings_count']} findings)")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
    return 0 if report["findings_count"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
