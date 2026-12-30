#!/usr/bin/env python3
"""PocketBase Deployment & Collection API Rules Security Auditor (stdlib only)."""
from __future__ import annotations
import argparse
import ipaddress
import json
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


def is_loopback(addr: str) -> bool:
    s = addr.strip()
    if not s:
        return False
    try:
        return ipaddress.ip_address(s.strip("[]")).is_loopback
    except ValueError:
        pass
    if s.startswith(":"):
        return False
    host = (urlparse(s if "://" in s else f"http://{s}").hostname or "").lower()
    if host in {"localhost", "127.0.0.1", "::1"}:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _finding(rule_id: str, severity: str, path: str, message: str, remediation: str) -> dict[str, str]:
    return {"rule_id": rule_id, "severity": severity, "path": path, "message": message, "remediation": remediation}


def _is_env_ref(val: Any) -> bool:
    s = str(val or "").strip()
    return s.startswith("${") and s.endswith("}")


def audit_pocketbase(raw: str) -> dict[str, Any]:
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("PocketBase audit input must be a JSON object.")
    findings: list[dict[str, str]] = []

    srv = data.get("server") if isinstance(data.get("server"), dict) else {}
    http_bind = str(srv.get("http", "")).strip()
    https_bind = str(srv.get("https", "")).strip()
    if srv.get("dev") is True:
        findings.append(_finding(
            "PB-001", "HIGH", "server.dev",
            "PocketBase --dev mode is enabled, logging raw SQL queries and stack traces.",
            "Disable --dev in production deployments.",
        ))
    if http_bind and not is_loopback(http_bind):
        findings.append(_finding(
            "PB-002", "CRITICAL", "server.http",
            f"Public HTTP bind '{http_bind}' configured without --https TLS.",
            "Bind --http to 127.0.0.1:8090 behind a TLS reverse proxy or enable --https.",
        ))

    # Collection API rules audit (empty string "" means anyone/unauthenticated!)
    collections = data.get("collections") if isinstance(data.get("collections"), list) else []
    for col in collections:
        if not isinstance(col, dict):
            continue
        cname = str(col.get("name", "unknown"))
        for rule_key in ("createRule", "updateRule", "deleteRule"):
            if col.get(rule_key) == "":
                findings.append(_finding(
                    "PB-003", "CRITICAL", f"collections.{cname}.{rule_key}",
                    f"Collection '{cname}' sets {rule_key}='' (unauthenticated public write/delete access).",
                    "Restrict write rules to '@request.auth.id != \"\"' or lock with null (admin-only).",
                ))
        if col.get("listRule") == "" and cname.lower() in {"users", "accounts", "orders", "invoices", "audit_logs"}:
            findings.append(_finding(
                "PB-004", "CRITICAL", f"collections.{cname}.listRule",
                f"Sensitive collection '{cname}' sets listRule='' (publicly listable PII).",
                "Require owner check such as 'id = @request.auth.id' on sensitive collections.",
            ))

    # Inline SMTP / S3 credentials
    for sec_name, key_name in (("smtp", "password"), ("s3", "secret")):
        sec = data.get(sec_name) if isinstance(data.get(sec_name), dict) else {}
        val = str(sec.get(key_name, "")).strip()
        if val and not _is_env_ref(val):
            findings.append(_finding(
                "PB-005", "HIGH", f"{sec_name}.{key_name}",
                f"Hardcoded plaintext credential in {sec_name}.{key_name}.",
                "Inject credentials via environment variables or PocketBase encryption key.",
            ))

    rl = data.get("rateLimits") if isinstance(data.get("rateLimits"), dict) else {}
    if rl.get("enabled") is not True:
        findings.append(_finding(
            "PB-006", "MEDIUM", "rateLimits.enabled",
            "Built-in API rate limiting is disabled.",
            "Enable rateLimits.enabled=true to mitigate brute-force and scraping.",
        ))

    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - counts["CRITICAL"] * 25 - counts["HIGH"] * 12 - counts["MEDIUM"] * 6 - counts["LOW"] * 2)
    return {"score": score, "counts": counts, "findings": findings}


VULN_PB = json.dumps({
    "server": {"http": "0.0.0.0:8090", "https": "", "dev": True},
    "collections": [
        {"name": "users", "listRule": "", "createRule": "", "updateRule": "", "deleteRule": ""},
    ],
    "smtp": {"password": "my_smtp_password_123"},
    "s3": {"secret": "aws_secret_hardcoded"},
    "rateLimits": {"enabled": False},
})

HARDENED_PB = json.dumps({
    "server": {"http": "127.0.0.1:8090", "https": "0.0.0.0:443", "dev": False},
    "collections": [
        {"name": "users", "listRule": "id = @request.auth.id", "createRule": "@request.auth.id != ''", "updateRule": "id = @request.auth.id", "deleteRule": None},
    ],
    "smtp": {"password": "${PB_SMTP_PASS}"},
    "s3": {"secret": "${PB_S3_SECRET}"},
    "rateLimits": {"enabled": True},
})


def run_self_test() -> None:
    rv = audit_pocketbase(VULN_PB)
    assert rv["counts"]["CRITICAL"] == 5, rv
    assert rv["counts"]["HIGH"] == 3, rv
    assert rv["counts"]["MEDIUM"] == 1, rv

    rh = audit_pocketbase(HARDENED_PB)
    assert len(rh["findings"]) == 0 and rh["score"] == 100, rh
    print("[PASS] PocketBase security auditor self-test (2/2 assertions)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit PocketBase deployment JSON & collection rules.")
    ap.add_argument("config", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.config:
        ap.error("Provide path to PocketBase JSON or --self-test")
    res = audit_pocketbase(Path(args.config).read_text(encoding="utf-8"))
    print(json.dumps(res, indent=2) if args.json else f"Score: {res['score']}/100 | {res['counts']}")
    sys.exit(1 if res["counts"]["CRITICAL"] > 0 else 0)


if __name__ == "__main__":
    main()
