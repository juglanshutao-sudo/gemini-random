#!/usr/bin/env python3
"""Prefect profiles.toml / server TOML security auditor (stdlib tomllib)."""
from __future__ import annotations
import argparse
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}
WEAK_AUTH = {"admin:admin", "prefect:prefect", "user:pass", "changeme", "password"}


def is_loopback(url: str) -> bool:
    host = (urlparse(url if "://" in url else f"http://{url}").hostname or "").lower()
    return host in LOOPBACK_HOSTS


def strip_toml_comment(line: str) -> str:
    in_dq = False
    in_sq = False
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and in_dq:
            i += 2
            continue
        if ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == "#" and not in_dq and not in_sq:
            return line[:i]
        i += 1
    return line


def _finding(rule_id: str, severity: str, scope: str, message: str, remediation: str) -> dict[str, str]:
    return {
        "rule_id": rule_id,
        "severity": severity,
        "scope": scope,
        "message": message,
        "remediation": remediation,
    }


def _audit_kv(scope: str, kv: dict[str, Any], findings: list[dict[str, str]]) -> None:
    norm = {k.upper(): v for k, v in kv.items()}

    api_key = str(norm.get("PREFECT_API_KEY", "")).strip()
    if api_key and not (api_key.startswith("${") and api_key.endswith("}")):
        findings.append(_finding(
            "PF-001", "CRITICAL", f"{scope}.PREFECT_API_KEY",
            "Hardcoded PREFECT_API_KEY found in TOML profile.",
            "Inject PREFECT_API_KEY via runtime environment or secret manager instead of committing it to profiles.toml.",
        ))

    db_url = str(norm.get("PREFECT_API_DATABASE_CONNECTION_URL", "")).strip()
    if db_url:
        m = re.search(r"://[^:/\s]+:([^@/\s]+)@", db_url)
        if m and not (m.group(1).startswith("${") and m.group(1).endswith("}")):
            findings.append(_finding(
                "PF-001", "CRITICAL", f"{scope}.PREFECT_API_DATABASE_CONNECTION_URL",
                "Hardcoded database password in PREFECT_API_DATABASE_CONNECTION_URL.",
                "Use environment interpolation or IAM/secret-injected credentials.",
            ))
        if "sslmode=disable" in db_url.lower():
            findings.append(_finding(
                "PF-001", "HIGH", f"{scope}.PREFECT_API_DATABASE_CONNECTION_URL",
                "Database connection explicitly disables TLS (sslmode=disable).",
                "Set sslmode=require or sslmode=verify-full.",
            ))

    api_url = str(norm.get("PREFECT_API_URL", "")).strip()
    if api_url.lower().startswith("http://") and not is_loopback(api_url):
        findings.append(_finding(
            "PF-002", "CRITICAL", f"{scope}.PREFECT_API_URL",
            f"PREFECT_API_URL '{api_url}' uses plaintext HTTP on a non-loopback host.",
            "Use https:// for remote Prefect Server / Cloud endpoints.",
        ))

    skip_tls = norm.get("PREFECT_API_TLS_INSECURE_SKIP_VERIFY")
    if skip_tls is True or str(skip_tls).lower() == "true":
        findings.append(_finding(
            "PF-003", "HIGH", f"{scope}.PREFECT_API_TLS_INSECURE_SKIP_VERIFY",
            "TLS certificate verification is disabled (PREFECT_API_TLS_INSECURE_SKIP_VERIFY=true).",
            "Remove this flag and configure a trusted CA bundle via SSL_CERT_FILE.",
        ))

    srv_host = str(norm.get("PREFECT_SERVER_API_HOST", "")).strip()
    auth_str = str(norm.get("PREFECT_SERVER_API_AUTH_STRING", norm.get("PREFECT_API_AUTH_STRING", ""))).strip()
    if srv_host in {"0.0.0.0", "::"} and not auth_str:
        findings.append(_finding(
            "PF-003", "HIGH", f"{scope}.PREFECT_SERVER_API_HOST",
            f"Prefect server binds '{srv_host}' without PREFECT_SERVER_API_AUTH_STRING.",
            "Bind to 127.0.0.1 behind an authenticating proxy or configure PREFECT_SERVER_API_AUTH_STRING.",
        ))

    if auth_str and not (auth_str.startswith("${") and auth_str.endswith("}")):
        if auth_str.lower() in WEAK_AUTH or len(auth_str) < 12:
            findings.append(_finding(
                "PF-004", "HIGH", f"{scope}.PREFECT_API_AUTH_STRING",
                "Weak or short Prefect basic auth string detected.",
                "Use a strong, high-entropy credential (>= 16 chars) injected from environment secrets.",
            ))

    if norm.get("PREFECT_DEBUG_MODE") is True or str(norm.get("PREFECT_DEBUG_MODE", "")).lower() == "true":
        findings.append(_finding(
            "PF-005", "MEDIUM", f"{scope}.PREFECT_DEBUG_MODE",
            "PREFECT_DEBUG_MODE is enabled.",
            "Disable PREFECT_DEBUG_MODE in production environments.",
        ))
    if str(norm.get("PREFECT_LOGGING_LEVEL", "")).upper() == "DEBUG":
        findings.append(_finding(
            "PF-005", "MEDIUM", f"{scope}.PREFECT_LOGGING_LEVEL",
            "PREFECT_LOGGING_LEVEL is set to DEBUG.",
            "Set PREFECT_LOGGING_LEVEL to INFO or WARNING.",
        ))

    if norm.get("PREFECT_SERVER_ANALYTICS_ENABLED") is True:
        findings.append(_finding(
            "PF-006", "LOW", f"{scope}.PREFECT_SERVER_ANALYTICS_ENABLED",
            "Prefect server analytics telemetry is enabled.",
            "Set PREFECT_SERVER_ANALYTICS_ENABLED = false in air-gapped or compliance-scoped deployments.",
        ))


def audit_toml(raw: str) -> dict[str, Any]:
    data = tomllib.loads(raw)
    findings: list[dict[str, str]] = []

    profiles = data.get("profiles")
    if isinstance(profiles, dict):
        for pname, pval in profiles.items():
            if isinstance(pval, dict):
                _audit_kv(f"profiles.{pname}", pval, findings)
    top_kv = {k: v for k, v in data.items() if k != "profiles" and not isinstance(v, dict)}
    if top_kv:
        _audit_kv("root", top_kv, findings)
    for tk, tv in data.items():
        if tk != "profiles" and isinstance(tv, dict):
            _audit_kv(tk, tv, findings)

    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - counts["CRITICAL"] * 25 - counts["HIGH"] * 12 - counts["MEDIUM"] * 6 - counts["LOW"] * 2)
    return {"score": score, "counts": counts, "findings": findings}


VULN_TOML = """active = "prod"

[profiles.prod]
PREFECT_API_URL = "http://prefect.internal.example.com:4200/api"
PREFECT_API_KEY = "pnu_live_hardcoded_secret_token_999"
PREFECT_API_DATABASE_CONNECTION_URL = "postgresql+asyncpg://prefect:supersecret@db.internal:5432/prefect?sslmode=disable"
PREFECT_API_TLS_INSECURE_SKIP_VERIFY = true
PREFECT_SERVER_API_HOST = "0.0.0.0"
PREFECT_DEBUG_MODE = true
PREFECT_LOGGING_LEVEL = "DEBUG"
PREFECT_SERVER_ANALYTICS_ENABLED = true
"""

HARDENED_TOML = """active = "prod"

[profiles.prod]
PREFECT_API_URL = "https://prefect.internal.example.com/api"
PREFECT_API_DATABASE_CONNECTION_URL = "postgresql+asyncpg://prefect:${PREFECT_DB_PASS}@db.internal:5432/prefect?sslmode=verify-full"
PREFECT_API_TLS_INSECURE_SKIP_VERIFY = false
PREFECT_SERVER_API_HOST = "127.0.0.1"
PREFECT_DEBUG_MODE = false
PREFECT_LOGGING_LEVEL = "INFO"
PREFECT_SERVER_ANALYTICS_ENABLED = false
"""


def run_self_test() -> None:
    r_v = audit_toml(VULN_TOML)
    assert r_v["counts"]["CRITICAL"] == 3, r_v
    assert r_v["counts"]["HIGH"] >= 3, r_v
    assert r_v["score"] == 0, r_v

    r_h = audit_toml(HARDENED_TOML)
    assert len(r_h["findings"]) == 0, r_h
    assert r_h["score"] == 100, r_h

    r_lb = audit_toml('[profiles.local]\nPREFECT_API_URL = "http://127.0.0.1:4200/api"\n')
    assert len(r_lb["findings"]) == 0, r_lb

    assert strip_toml_comment('a = "hello \\"#notcomment" # real') == 'a = "hello \\"#notcomment" '
    print("[PASS] Prefect TOML auditor self-test (4/4 assertions)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit Prefect profiles.toml / server TOML configuration.")
    ap.add_argument("config", nargs="?", help="Path to profiles.toml")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.config:
        ap.error("Provide path to profiles.toml or --self-test")
    res = audit_toml(Path(args.config).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Prefect Security Score: {res['score']}/100 | Counts: {res['counts']}")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['scope']}): {f['message']}")
    sys.exit(1 if res["counts"]["CRITICAL"] > 0 else 0)


if __name__ == "__main__":
    main()
