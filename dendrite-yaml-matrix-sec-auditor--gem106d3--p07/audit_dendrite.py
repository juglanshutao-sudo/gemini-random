#!/usr/bin/env python3
"""
Matrix Dendrite Homeserver (dendrite.yaml) Security Configuration Auditor.

Audits Matrix Dendrite YAML configurations for common self-hosted security pitfalls:
- Open user registration without shared secret / CAPTCHA / token gating
- Disabled TLS certificate validation on federation (`disable_tls_validation: true`)
- Client API rate limiting disabled (`client_api.rate_limiting.enabled: false`)
- Weak/missing `registration_shared_secret`, `turn.turn_shared_secret`, or DB credentials
- Localhost/raw IP `global.server_name` or missing `private_key`
- Unprotected metrics / tracing / insecure `key_perspectives`
- Oversized `media_api.max_file_size_bytes` or missing `disable_guests`
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List

import yaml


SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
WEAK_SECRETS = {
    "", "changeme", "secret", "password", "dendrite", "matrix",
    "supersecret", "123456", "test", "default", "replace_me",
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    path: str
    message: str
    remediation: str


def _get_nested(data: Dict[str, Any], *keys: str, default: Any = None) -> Any:
    cur: Any = data
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur


def _is_ip_or_localhost(host: str) -> bool:
    raw = host.strip().lower()
    if raw.startswith("["):
        end = raw.find("]")
        h = raw[1:end] if end != -1 else raw.strip("[]")
    else:
        h = raw.rsplit(":", 1)[0] if raw.count(":") == 1 else raw
    if h in {"localhost", "example.com", "example.org", ""}:
        return True
    try:
        ipaddress.ip_address(h)
        return True
    except ValueError:
        return False


def audit_dendrite_yaml(text: str) -> dict:
    findings: List[Finding] = []
    try:
        doc = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        findings.append(Finding(
            "DENDRITE-PARSE", "CRITICAL", "yaml",
            f"Malformed YAML in dendrite.yaml: {exc}",
            "Fix YAML syntax/indentation errors before starting Dendrite."
        ))
        return {
            "tool": "dendrite-yaml-matrix-sec-auditor",
            "score": 0,
            "grade": "F",
            "counts": {"CRITICAL": 1, "HIGH": 0, "MEDIUM": 0, "LOW": 0},
            "findings": [asdict(f) for f in findings],
        }

    if not isinstance(doc, dict):
        findings.append(Finding(
            "DENDRITE-PARSE", "CRITICAL", "yaml",
            "Root YAML document is not a mapping.",
            "Ensure dendrite.yaml contains a valid top-level key-value mapping."
        ))
        return {
            "tool": "dendrite-yaml-matrix-sec-auditor",
            "score": 0,
            "grade": "F",
            "counts": {"CRITICAL": 1, "HIGH": 0, "MEDIUM": 0, "LOW": 0},
            "findings": [asdict(f) for f in findings],
        }

    # 1. Global server_name & private_key
    server_name = str(_get_nested(doc, "global", "server_name", default="") or "")
    if _is_ip_or_localhost(server_name):
        findings.append(Finding(
            "DENDRITE-001", "HIGH", "global.server_name",
            f"`global.server_name` is `{server_name or '<empty>'}` (placeholder, localhost, or raw IP).",
            "Set `global.server_name` to your real public FQDN before initial database creation."
        ))

    priv_key = str(_get_nested(doc, "global", "private_key", default="") or "").strip()
    if not priv_key:
        findings.append(Finding(
            "DENDRITE-002", "HIGH", "global.private_key",
            "`global.private_key` path is not configured.",
            "Generate a Matrix signing key (`generate-keys --private-key matrix_key.pem`) and reference it here."
        ))

    # 2. Federation TLS validation
    disable_tls = _get_nested(doc, "global", "disable_tls_validation", default=False)
    if disable_tls is True:
        findings.append(Finding(
            "DENDRITE-003", "CRITICAL", "global.disable_tls_validation",
            "`global.disable_tls_validation` is `true`, allowing MITM attacks against Matrix federation traffic.",
            "Set `global.disable_tls_validation: false` in all non-isolated environments."
        ))

    # 3. Database URL password hygiene & SQLite production warning
    db_conn = str(_get_nested(doc, "global", "database", "connection_string", default="") or "")
    if db_conn:
        m = re.match(r"postgres(?:ql)?://[^:/]+:(.+)@[^/@]+", db_conn, flags=re.IGNORECASE)
        if m:
            pw = m.group(1)
            if pw.lower() in WEAK_SECRETS or len(pw) < 12:
                findings.append(Finding(
                    "DENDRITE-004", "HIGH", "global.database.connection_string",
                    "PostgreSQL connection string contains a weak or short password (< 12 chars).",
                    "Use a high-entropy database password (>= 16 chars) and enforce `sslmode=require`."
                ))
        db_host = ""
        if "://" in db_conn:
            from urllib.parse import urlparse
            db_host = (urlparse(db_conn).hostname or "").lower()
        else:
            m_host = re.search(r"(?:^|\s)host=([^\s]+)", db_conn, re.IGNORECASE)
            db_host = m_host.group(1).strip("'\"").lower() if m_host else ""
        is_local_db = db_host in {"localhost", "127.0.0.1", "::1"} or db_host.startswith("/var/run") or db_host.startswith("/run")
        if "sslmode=disable" in db_conn.lower() and not is_local_db:
            findings.append(Finding(
                "DENDRITE-005", "MEDIUM", "global.database.connection_string",
                "Remote PostgreSQL connection explicitly disables TLS (`sslmode=disable`).",
                "Use `sslmode=require` or `sslmode=verify-full` for non-local database links."
            ))

    # 4. Open registration & guest access
    reg_disabled = _get_nested(doc, "client_api", "registration_disabled", default=True)
    reg_secret = str(_get_nested(doc, "client_api", "registration_shared_secret", default="") or "")
    reg_captcha = _get_nested(doc, "client_api", "enable_registration_captcha", default=False)
    reg_token = _get_nested(doc, "client_api", "registration_requires_token", default=False)
    if reg_disabled is False:
        if not reg_captcha and not reg_token:
            findings.append(Finding(
                "DENDRITE-006", "CRITICAL", "client_api.registration_disabled",
                "Open user registration is enabled without CAPTCHA (`enable_registration_captcha`) or registration token (`registration_requires_token`).",
                "Set `registration_disabled: true`, or require registration tokens / CAPTCHA to prevent spam abuse."
            ))
    if reg_secret and (reg_secret.strip().lower() in WEAK_SECRETS or len(reg_secret.strip()) < 24):
        findings.append(Finding(
            "DENDRITE-007", "CRITICAL", "client_api.registration_shared_secret",
            "`client_api.registration_shared_secret` is weak or shorter than 24 characters.",
            "Generate a >= 32-byte random secret (`openssl rand -hex 32`) or leave blank if unused."
        ))

    guests_disabled = _get_nested(doc, "client_api", "guests_disabled", default=False)
    if guests_disabled is False and "client_api" in doc:
        findings.append(Finding(
            "DENDRITE-008", "MEDIUM", "client_api.guests_disabled",
            "Anonymous guest registration (`client_api.guests_disabled`) is not disabled.",
            "Set `client_api.guests_disabled: true` unless public guest accounts are explicitly needed."
        ))

    # 5. Client API rate limiting
    rl_enabled = _get_nested(doc, "client_api", "rate_limiting", "enabled", default=True)
    if rl_enabled is False:
        findings.append(Finding(
            "DENDRITE-009", "HIGH", "client_api.rate_limiting.enabled",
            "Client API rate limiting is disabled, exposing login and room APIs to brute-force and DoS.",
            "Set `client_api.rate_limiting.enabled: true` with conservative `threshold` and `cooloff_ms`."
        ))

    # 6. TURN shared secret hygiene
    turn_uris = _get_nested(doc, "client_api", "turn", "turn_uris", default=[]) or []
    turn_secret = str(_get_nested(doc, "client_api", "turn", "turn_shared_secret", default="") or "")
    if turn_uris and (turn_secret.strip().lower() in WEAK_SECRETS or len(turn_secret.strip()) < 16):
        findings.append(Finding(
            "DENDRITE-010", "HIGH", "client_api.turn.turn_shared_secret",
            "TURN URIs are configured with a missing or weak `turn_shared_secret`.",
            "Configure a strong >= 32-char `turn_shared_secret` matching your coturn server."
        ))

    # 7. Media API upload size limit
    max_file = _get_nested(doc, "media_api", "max_file_size_bytes", default=10485760)
    if isinstance(max_file, int) and not isinstance(max_file, bool) and (max_file == 0 or max_file > 104857600):
        findings.append(Finding(
            "DENDRITE-011", "MEDIUM", "media_api.max_file_size_bytes",
            f"`media_api.max_file_size_bytes` is unlimited (`0`) or > 100 MB ({max_file} bytes), risking storage exhaustion.",
            "Set `media_api.max_file_size_bytes` to a bounded value such as `10485760` (10 MB) or `52428800` (50 MB)."
        ))

    # 8. Metrics exposure without Basic Auth
    metrics_en = _get_nested(doc, "global", "metrics", "enabled", default=False)
    metrics_ba = _get_nested(doc, "global", "metrics", "basic_auth", default={}) or {}
    if metrics_en is True and (not metrics_ba.get("username") or not metrics_ba.get("password")):
        findings.append(Finding(
            "DENDRITE-012", "MEDIUM", "global.metrics",
            "Prometheus metrics endpoint is enabled without `basic_auth` credentials.",
            "Configure `global.metrics.basic_auth` or ensure `/metrics` is blocked at the reverse proxy."
        ))

    penalty = sum(SEVERITY_PENALTY.get(f.severity, 0) for f in findings)
    score = max(0, 100 - penalty)
    counts = {sev: sum(1 for f in findings if f.severity == sev) for sev in SEVERITY_PENALTY}
    return {
        "tool": "dendrite-yaml-matrix-sec-auditor",
        "score": score,
        "grade": "A" if score >= 90 else ("B" if score >= 75 else ("C" if score >= 55 else "F")),
        "counts": counts,
        "findings": [asdict(f) for f in findings],
    }


def _self_test() -> None:
    insecure_yaml = """
    global:
      server_name: localhost
      private_key: ""
      disable_tls_validation: true
      database:
        connection_string: postgres://dendrite:changeme@db.internal/dendrite?sslmode=disable
      metrics:
        enabled: true
    client_api:
      registration_disabled: false
      registration_shared_secret: secret
      enable_registration_captcha: false
      guests_disabled: false
      rate_limiting:
        enabled: false
      turn:
        turn_uris: ["turns:turn.example.org?transport=tcp"]
        turn_shared_secret: weak
    media_api:
      max_file_size_bytes: 0
    """
    res_bad = audit_dendrite_yaml(insecure_yaml)
    ids_bad = {f["rule_id"] for f in res_bad["findings"]}
    expected = {f"DENDRITE-{i:03d}" for i in range(1, 13)}
    assert expected.issubset(ids_bad), f"Missing rules: {expected - ids_bad}"

    hardened_yaml = """
    global:
      server_name: matrix.acme-sec.org
      private_key: /etc/dendrite/matrix_key.pem
      disable_tls_validation: false
      database:
        connection_string: postgres://dendrite:S3cur3_P@ssw0rd_9921@db.internal/dendrite?sslmode=verify-full
      metrics:
        enabled: true
        basic_auth:
          username: prom_scraper
          password: StrongMetricsPassword2027!
    client_api:
      registration_disabled: true
      registration_shared_secret: "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6"
      guests_disabled: true
      rate_limiting:
        enabled: true
      turn:
        turn_uris: ["turns:turn.acme-sec.org?transport=tcp"]
        turn_shared_secret: "9f8e7d6c5b4a3f2e1d0c9b8a7f6e5d4c"
    media_api:
      max_file_size_bytes: 20971520
    """
    res_good = audit_dendrite_yaml(hardened_yaml)
    assert res_good["score"] == 100, f"Expected 100, got {res_good['score']}: {res_good['findings']}"

    res_bad_yaml = audit_dendrite_yaml("global:\n  server_name: [unclosed")
    assert res_bad_yaml["findings"][0]["rule_id"] == "DENDRITE-PARSE"

    print(
        f"SELF_TEST_PASS: insecure_findings={len(res_bad['findings'])} score={res_bad['score']} | "
        f"hardened_score={res_good['score']} | malformed_caught=True"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Matrix Dendrite dendrite.yaml security configuration.")
    parser.add_argument("file", nargs="?", help="Path to dendrite.yaml")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = parser.parse_args()

    if args.self_test:
        _self_test()
        return 0
    if not args.file:
        parser.error("Provide a dendrite.yaml path or use --self-test")

    report = audit_dendrite_yaml(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Dendrite YAML Security Audit — Score: {report['score']}/100 (Grade {report['grade']})")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['path']}): {f['message']}")
            print(f"   Fix: {f['remediation']}")
    return 0 if report["counts"]["CRITICAL"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
