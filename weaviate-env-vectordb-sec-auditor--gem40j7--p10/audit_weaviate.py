#!/usr/bin/env python3
"""Weaviate .env / Compose Environment Security Auditor (stdlib only)."""
from __future__ import annotations
import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

WEAK_KEYS = {"", "secret", "changeme", "weaviate", "user-a-key", "readonly-key", "test", "123456"}


def is_loopback(url: str) -> bool:
    host = (urlparse(url if "://" in url else f"http://{url}").hostname or "").lower()
    if host in {"localhost", "127.0.0.1", "::1"}:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def parse_env(raw: str) -> tuple[dict[str, str], list[str]]:
    kv: dict[str, str] = {}
    dups: list[str] = []
    for raw_line in raw.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip().upper()
        v = v.strip()
        if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
            v = v[1:-1]
        if k in kv:
            dups.append(k)
        kv[k] = v
    return kv, dups


def _finding(rule_id: str, severity: str, key: str, message: str, remediation: str) -> dict[str, str]:
    return {"rule_id": rule_id, "severity": severity, "key": key, "message": message, "remediation": remediation}


def audit_weaviate_env(raw: str) -> dict[str, Any]:
    kv, dups = parse_env(raw)
    findings: list[dict[str, str]] = []

    if kv.get("AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED", "true").lower() == "true":
        findings.append(_finding(
            "WV-001", "CRITICAL", "AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED",
            "Anonymous unauthenticated access is enabled (or defaulted to true).",
            "Set AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED=false.",
        ))

    apikey_on = kv.get("AUTHENTICATION_APIKEY_ENABLED", "false").lower() == "true"
    oidc_on = kv.get("AUTHENTICATION_OIDC_ENABLED", "false").lower() == "true"
    if not apikey_on and not oidc_on:
        findings.append(_finding(
            "WV-002", "CRITICAL", "AUTHENTICATION_APIKEY_ENABLED",
            "Neither API key nor OIDC authentication is enabled.",
            "Enable AUTHENTICATION_APIKEY_ENABLED=true or configure OIDC.",
        ))

    if apikey_on:
        keys = [s.strip() for s in kv.get("AUTHENTICATION_APIKEY_ALLOWED_KEYS", "").split(",") if s.strip()]
        if not keys:
            findings.append(_finding(
                "WV-002", "CRITICAL", "AUTHENTICATION_APIKEY_ALLOWED_KEYS",
                "API key auth is enabled without any allowed keys configured.",
                "Inject strong >= 32-char keys via secret manager.",
            ))
        for k in keys:
            if not (k.startswith("${") and k.endswith("}")):
                if len(k) < 16 or k.lower() in WEAK_KEYS:
                    findings.append(_finding(
                        "WV-003", "CRITICAL", "AUTHENTICATION_APIKEY_ALLOWED_KEYS",
                        "Weak or short (<16 chars) hardcoded Weaviate API key detected.",
                        "Rotate to cryptographically random >= 32-char keys.",
                    ))
                    break

    if kv.get("AUTHORIZATION_ADMINLIST_ENABLED", "false").lower() != "true" and kv.get("AUTHORIZATION_RBAC_ENABLED", "false").lower() != "true":
        findings.append(_finding(
            "WV-004", "HIGH", "AUTHORIZATION_ADMINLIST_ENABLED",
            "Neither AdminList nor RBAC authorization is enabled; all authenticated users have full admin privileges.",
            "Enable AUTHORIZATION_ADMINLIST_ENABLED=true or AUTHORIZATION_RBAC_ENABLED=true.",
        ))

    origin = kv.get("ORIGIN", "")
    if origin.lower().startswith("http://") and not is_loopback(origin):
        findings.append(_finding(
            "WV-005", "HIGH", "ORIGIN",
            f"ORIGIN '{origin}' uses plaintext HTTP on a non-loopback host.",
            "Serve Weaviate over HTTPS and set ORIGIN=https://...",
        ))

    if kv.get("LOG_LEVEL", "info").lower() in {"debug", "trace"}:
        findings.append(_finding(
            "WV-006", "MEDIUM", "LOG_LEVEL",
            f"LOG_LEVEL is '{kv.get('LOG_LEVEL')}', risking query/vector payload leakage.",
            "Set LOG_LEVEL=info or warning.",
        ))
    if kv.get("DISABLE_TELEMETRY", "false").lower() != "true":
        findings.append(_finding(
            "WV-006", "MEDIUM", "DISABLE_TELEMETRY",
            "DISABLE_TELEMETRY is false or omitted.",
            "Set DISABLE_TELEMETRY=true in restricted deployments.",
        ))

    for d in sorted(set(dups)):
        findings.append(_finding(
            "WV-007", "HIGH", f"duplicate:{d}",
            f"Duplicate environment key '{d}' detected.",
            "Keep each key unique so earlier credentials or settings are not silently shadowed.",
        ))

    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - counts["CRITICAL"] * 25 - counts["HIGH"] * 12 - counts["MEDIUM"] * 6 - counts["LOW"] * 2)
    return {"score": score, "counts": counts, "findings": findings}


VULN_ENV = """AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED=true
AUTHENTICATION_APIKEY_ENABLED=true
AUTHENTICATION_APIKEY_ALLOWED_KEYS=user-a-key
AUTHORIZATION_ADMINLIST_ENABLED=false
ORIGIN=http://weaviate.corp.example.com:8080
LOG_LEVEL=debug
DISABLE_TELEMETRY=false
"""

HARDENED_ENV = """AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED=false
AUTHENTICATION_APIKEY_ENABLED=true
AUTHENTICATION_APIKEY_ALLOWED_KEYS=${WEAVIATE_ADMIN_KEY}
AUTHORIZATION_ADMINLIST_ENABLED=true
AUTHORIZATION_ADMINLIST_USERS=admin@corp.example.com
ORIGIN=https://weaviate.corp.example.com
LOG_LEVEL=info
DISABLE_TELEMETRY=true
"""


def run_self_test() -> None:
    rv = audit_weaviate_env(VULN_ENV)
    assert rv["counts"]["CRITICAL"] == 2, rv
    assert rv["counts"]["HIGH"] == 2, rv
    assert rv["counts"]["MEDIUM"] == 2, rv

    rh = audit_weaviate_env(HARDENED_ENV)
    assert len(rh["findings"]) == 0 and rh["score"] == 100, rh
    print("[PASS] Weaviate .env auditor self-test (2/2 assertions)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit Weaviate .env configuration.")
    ap.add_argument("config", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.config:
        ap.error("Provide path to .env file or --self-test")
    res = audit_weaviate_env(Path(args.config).read_text(encoding="utf-8"))
    print(json.dumps(res, indent=2) if args.json else f"Score: {res['score']}/100 | {res['counts']}")
    sys.exit(1 if res["counts"]["CRITICAL"] > 0 else 0)


if __name__ == "__main__":
    main()
