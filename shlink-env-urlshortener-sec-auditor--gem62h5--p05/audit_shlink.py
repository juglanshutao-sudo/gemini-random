#!/usr/bin/env python3
"""Shlink (.env) Self-Hosted URL Shortener Security Auditor.

Audits Shlink environment configuration files against production security,
TLS/HTTPS, database encryption, API key entropy, CORS, and privacy hardening
best practices.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import urlparse

WEAK_SECRETS = {
    "",
    "changeme",
    "change-me",
    "change_me",
    "secret",
    "password",
    "shlink",
    "admin",
    "root",
    "test",
    "123456",
    "12345678",
    "example",
    "default",
    "your-api-key",
    "super-secret",
}

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "db", "database", "postgres", "mariadb", "mysql", "redis"}
TRUTHY = {"1", "true", "yes", "on"}
FALSY = {"0", "false", "no", "off"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str
    line: int = 0


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq: Dict[str, int] = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def parse_env_value(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        return ""
    if raw[0] in ('"', "'"):
        quote = raw[0]
        out: List[str] = []
        i = 1
        while i < len(raw):
            ch = raw[i]
            if quote == '"' and ch == "\\" and i + 1 < len(raw):
                nxt = raw[i + 1]
                esc_map = {"n": "\n", "r": "\r", "t": "\t", '"': '"', "\\": "\\"}
                out.append(esc_map.get(nxt, nxt))
                i += 2
                continue
            if ch == quote:
                break
            out.append(ch)
            i += 1
        return "".join(out)
    # Unquoted: strip inline comment preceded by whitespace
    m = re.search(r"\s+#", raw)
    if m:
        raw = raw[: m.start()]
    return raw.strip()


def parse_env_text(text: str) -> Dict[str, Tuple[str, int]]:
    env: Dict[str, Tuple[str, int]] = {}
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        key, val_raw = line.split("=", 1)
        key = key.strip()
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key):
            continue
        env[key] = (parse_env_value(val_raw), lineno)
    return env


def is_remote_host(host: str) -> bool:
    h = host.strip().lower().strip("[]")
    if not h or h in LOCAL_HOSTS:
        return False
    if h.startswith("127.") or h.endswith(".local"):
        return False
    return True


def safe_urlparse(url: str):
    try:
        p = urlparse(url)
        _ = p.port
        return p
    except ValueError:
        return None


def audit_env(env: Dict[str, Tuple[str, int]]) -> List[Finding]:
    findings: List[Finding] = []

    def get(k: str) -> Tuple[str, int]:
        return env.get(k, ("", 0))

    # 1. HTTPS enforcement
    is_https, ln = get("IS_HTTPS_ENABLED")
    if is_https.lower() in FALSY or (not is_https and "DEFAULT_DOMAIN" in env):
        findings.append(
            Finding(
                rule_id="SHLINK-001",
                severity="HIGH",
                key="IS_HTTPS_ENABLED",
                message=f"IS_HTTPS_ENABLED is '{is_https or '<unset>'}'; generated short URLs will use plaintext HTTP.",
                remediation="Set IS_HTTPS_ENABLED=true behind a TLS-terminating reverse proxy.",
                line=ln,
            )
        )

    # 2. DEFAULT_DOMAIN validation
    domain, ln = get("DEFAULT_DOMAIN")
    if not domain:
        findings.append(
            Finding(
                rule_id="SHLINK-002",
                severity="MEDIUM",
                key="DEFAULT_DOMAIN",
                message="DEFAULT_DOMAIN is unset; Shlink cannot enforce canonical host routing.",
                remediation="Set DEFAULT_DOMAIN to your production FQDN (without scheme), e.g., sho.rt.",
                line=ln,
            )
        )
    else:
        if domain.lower().startswith(("http://", "https://")):
            findings.append(
                Finding(
                    rule_id="SHLINK-003",
                    severity="MEDIUM",
                    key="DEFAULT_DOMAIN",
                    message=f"DEFAULT_DOMAIN ('{domain}') includes a URL scheme, which can break redirect host matching.",
                    remediation="Remove the scheme prefix and specify only the hostname (e.g., s.example.com).",
                    line=ln,
                )
            )
        elif domain.lower().split(":")[0] in {"localhost", "127.0.0.1", "0.0.0.0"}:
            findings.append(
                Finding(
                    rule_id="SHLINK-003",
                    severity="MEDIUM",
                    key="DEFAULT_DOMAIN",
                    message=f"DEFAULT_DOMAIN is set to loopback/wildcard '{domain}'.",
                    remediation="Use a public or internal FQDN rather than localhost/0.0.0.0.",
                    line=ln,
                )
            )

    # 3. INITIAL_API_KEY strength
    api_key, ln = get("INITIAL_API_KEY")
    if api_key:
        if api_key.lower() in WEAK_SECRETS or len(api_key) < 24 or shannon_entropy(api_key) < 3.2:
            findings.append(
                Finding(
                    rule_id="SHLINK-004",
                    severity="CRITICAL",
                    key="INITIAL_API_KEY",
                    message="INITIAL_API_KEY has low entropy or uses a weak/short placeholder value.",
                    remediation="Generate a cryptographically random >=32-char API key (e.g., `openssl rand -hex 24`) or omit and create via CLI.",
                    line=ln,
                )
            )

    # 4. Database credentials & TLS
    db_driver, _ = get("DB_DRIVER")
    db_pass, ln_pass = get("DB_PASSWORD")
    db_host, ln_host = get("DB_HOST")
    db_user, ln_user = get("DB_USER")
    db_ssl, _ = get("DB_USE_ENCRYPTION")
    if db_driver.lower() in {"postgres", "maria", "mariadb", "mysql", "mssql"}:
        if not db_pass or db_pass.lower() in WEAK_SECRETS or len(db_pass) < 14:
            findings.append(
                Finding(
                    rule_id="SHLINK-005",
                    severity="CRITICAL",
                    key="DB_PASSWORD",
                    message=f"Database driver '{db_driver}' is configured with a missing or weak DB_PASSWORD.",
                    remediation="Set a strong random DB_PASSWORD (>=16 chars) and inject via Docker/K8s secrets.",
                    line=ln_pass,
                )
            )
        if db_user.lower() in {"root", "postgres", "sa", "admin"}:
            findings.append(
                Finding(
                    rule_id="SHLINK-006",
                    severity="MEDIUM",
                    key="DB_USER",
                    message=f"DB_USER uses privileged superuser account '{db_user}'.",
                    remediation="Create a dedicated least-privilege database user for Shlink.",
                    line=ln_user,
                )
            )
        if db_host and is_remote_host(db_host) and db_ssl.lower() not in TRUTHY:
            findings.append(
                Finding(
                    rule_id="SHLINK-007",
                    severity="HIGH",
                    key="DB_HOST",
                    message=f"Remote database host '{db_host}' does not enforce TLS (DB_USE_ENCRYPTION != true).",
                    remediation="Enable DB_USE_ENCRYPTION=true and configure TLS certificates for remote database connections.",
                    line=ln_host,
                )
            )

    # 5. Redis security
    redis_servers, ln_redis = get("REDIS_SERVERS")
    if redis_servers:
        for entry in [x.strip() for x in redis_servers.split(",") if x.strip()]:
            parsed = safe_urlparse(entry if "://" in entry else f"tcp://{entry}")
            if parsed is None:
                findings.append(
                    Finding(
                        rule_id="SHLINK-008",
                        severity="MEDIUM",
                        key="REDIS_SERVERS",
                        message=f"Malformed Redis URI '{entry}' in REDIS_SERVERS.",
                        remediation="Use valid Redis URI syntax such as rediss://:password@host:6379.",
                        line=ln_redis,
                    )
                )
                continue
            scheme = (parsed.scheme or "").lower()
            host = parsed.hostname or ""
            if is_remote_host(host) and scheme not in {"rediss", "tls"}:
                findings.append(
                    Finding(
                        rule_id="SHLINK-008",
                        severity="HIGH",
                        key="REDIS_SERVERS",
                        message=f"Remote Redis server '{host}' uses unencrypted scheme '{scheme}'.",
                        remediation="Switch to TLS-encrypted Redis (rediss:// or tls://).",
                        line=ln_redis,
                    )
                )
            if not parsed.password:
                findings.append(
                    Finding(
                        rule_id="SHLINK-009",
                        severity="MEDIUM",
                        key="REDIS_SERVERS",
                        message=f"Redis server '{host or entry}' has no password in REDIS_SERVERS URI.",
                        remediation="Configure Redis ACL/requirepass and supply credentials via secret-managed URI.",
                        line=ln_redis,
                    )
                )

    # 6. CORS wildcard
    cors_origin, ln_cors = get("CORS_ALLOW_ORIGIN")
    if "*" in [o.strip() for o in cors_origin.split(",")]:
        findings.append(
            Finding(
                rule_id="SHLINK-010",
                severity="HIGH",
                key="CORS_ALLOW_ORIGIN",
                message="CORS_ALLOW_ORIGIN is set to wildcard '*', allowing any origin to issue browser requests.",
                remediation="Restrict CORS_ALLOW_ORIGIN to trusted Shlink web-client origins.",
                line=ln_cors,
            )
        )

    # 7. IP Anonymization / Privacy
    anon_ip, ln_anon = get("ANONYMIZE_REMOTE_ADDR")
    disable_track, _ = get("DISABLE_TRACKING")
    if anon_ip.lower() in FALSY and disable_track.lower() not in TRUTHY:
        findings.append(
            Finding(
                rule_id="SHLINK-011",
                severity="MEDIUM",
                key="ANONYMIZE_REMOTE_ADDR",
                message="ANONYMIZE_REMOTE_ADDR=false stores full visitor IP addresses while tracking is enabled.",
                remediation="Set ANONYMIZE_REMOTE_ADDR=true (default) for GDPR/privacy minimization.",
                line=ln_anon,
            )
        )

    # 8. Debug / Verbose error exposure
    debug_val, ln_dbg = get("SHELL_VERBOSITY")
    app_env, ln_app = get("APP_ENV")
    if app_env.lower() in {"dev", "development", "local"}:
        findings.append(
            Finding(
                rule_id="SHLINK-012",
                severity="HIGH",
                key="APP_ENV",
                message=f"APP_ENV is set to '{app_env}', which may expose debug traces in production.",
                remediation="Set APP_ENV=prod for production deployments.",
                line=ln_app,
            )
        )
    if debug_val.isdigit() and int(debug_val) >= 3:
        findings.append(
            Finding(
                rule_id="SHLINK-013",
                severity="LOW",
                key="SHELL_VERBOSITY",
                message=f"SHELL_VERBOSITY={debug_val} enables maximum debug logging, risking secret leakage in logs.",
                remediation="Set SHELL_VERBOSITY=0 or 1 in production.",
                line=ln_dbg,
            )
        )

    return findings


def compute_score(findings: List[Finding]) -> int:
    weights = {"CRITICAL": 30, "HIGH": 18, "MEDIUM": 10, "LOW": 4}
    penalty = sum(weights.get(f.severity, 5) for f in findings)
    return max(0, 100 - penalty)


def run_self_test() -> int:
    secure_cfg = """
    IS_HTTPS_ENABLED=true
    DEFAULT_DOMAIN=s.example.org
    INITIAL_API_KEY="9f8a7c6d5e4b3a29180f7e6d5c4b3a21"
    DB_DRIVER=postgres
    DB_HOST=db.internal.example.org
    DB_USER=shlink_app
    DB_PASSWORD="K9#vP2!mX8@qL5$zR3^wN7"
    DB_USE_ENCRYPTION=true
    REDIS_SERVERS="rediss://:R3d1sS3cr3tP@ss!@redis.example.org:6379"
    CORS_ALLOW_ORIGIN="https://app.shlink.io"
    ANONYMIZE_REMOTE_ADDR=true
    APP_ENV=prod
    """
    f_secure = audit_env(parse_env_text(secure_cfg))
    assert len(f_secure) == 0, f"Expected 0 findings on hardened config, got {f_secure}"

    vuln_cfg = """
    export IS_HTTPS_ENABLED=false # bad
    DEFAULT_DOMAIN=http://localhost:8080
    INITIAL_API_KEY=changeme
    DB_DRIVER=postgres
    DB_HOST=10.20.30.40
    DB_USER=postgres
    DB_PASSWORD=password
    REDIS_SERVERS="tcp://10.20.30.50:6379"
    CORS_ALLOW_ORIGIN="*"
    ANONYMIZE_REMOTE_ADDR=false
    APP_ENV=dev
    SHELL_VERBOSITY=3
    """
    f_vuln = audit_env(parse_env_text(vuln_cfg))
    ids = {f.rule_id for f in f_vuln}
    expected = {
        "SHLINK-001",
        "SHLINK-003",
        "SHLINK-004",
        "SHLINK-005",
        "SHLINK-006",
        "SHLINK-007",
        "SHLINK-008",
        "SHLINK-009",
        "SHLINK-010",
        "SHLINK-011",
        "SHLINK-012",
        "SHLINK-013",
    }
    assert expected.issubset(ids), f"Missing expected findings: {expected - ids}"

    # Malformed Redis URL resilience test
    bad_url_cfg = 'IS_HTTPS_ENABLED=true\nDEFAULT_DOMAIN=s.example.com\nREDIS_SERVERS="redis://[::1:6379"\n'
    f_bad = audit_env(parse_env_text(bad_url_cfg))
    assert any(f.rule_id == "SHLINK-008" for f in f_bad), "Expected SHLINK-008 for malformed Redis URI"

    print(
        f"SELF-TEST PASS: secure=0 findings (score=100), vulnerable={len(f_vuln)} findings (score={compute_score(f_vuln)}), malformed_uri=handled"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Shlink .env configuration for security misconfigurations.")
    parser.add_argument("env_file", nargs="?", help="Path to Shlink .env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.env_file:
        parser.error("Provide an env_file path or use --self-test.")

    text = Path(args.env_file).read_text(encoding="utf-8")
    env = parse_env_text(text)
    findings = audit_env(env)
    score = compute_score(findings)

    if args.json:
        print(json.dumps({"score": score, "findings": [asdict(f) for f in findings]}, indent=2, ensure_ascii=False))
    else:
        print(f"Shlink Security Audit Score: {score}/100 ({len(findings)} findings)")
        for f in findings:
            loc = f" (line {f.line})" if f.line else ""
            print(f"[{f.severity}] {f.rule_id} {f.key}{loc}: {f.message}\n  -> Fix: {f.remediation}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
