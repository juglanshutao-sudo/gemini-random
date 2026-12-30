#!/usr/bin/env python3
"""Meilisearch config.toml Security Auditor (stdlib tomllib)."""
from __future__ import annotations
import argparse
import json
import re
import sys
import tomllib
from pathlib import Path
import ipaddress
from typing import Any
from urllib.parse import urlparse

WEAK_KEYS = {
    "", "masterkey", "changeme", "secret", "password", "meilisearch",
    "a_sample_master_key", "your_master_key", "1234567890123456",
}


def _finding(rule_id: str, severity: str, key: str, message: str, remediation: str) -> dict[str, str]:
    return {
        "rule_id": rule_id,
        "severity": severity,
        "key": key,
        "message": message,
        "remediation": remediation,
    }


def _is_loopback_addr(addr: str) -> bool:
    s = addr.strip()
    if s.startswith(":"):
        return False
    host = (urlparse(f"http://{s}").hostname or "").lower()
    if host in {"localhost", "127.0.0.1", "::1"}:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _parse_bytes(val: Any) -> int | None:
    if isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if not isinstance(val, str):
        return None
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*(b|kb|kib|mb|mib|gb|gib|tb|tib)?\s*$", val.strip(), re.I)
    if not m:
        return None
    num = float(m.group(1))
    unit = (m.group(2) or "b").lower()
    mult = {
        "b": 1, "kb": 1000, "kib": 1024,
        "mb": 1000**2, "mib": 1024**2,
        "gb": 1000**3, "gib": 1024**3,
        "tb": 1000**4, "tib": 1024**4,
    }[unit]
    return int(num * mult)


def audit_toml(raw: str) -> dict[str, Any]:
    data = tomllib.loads(raw)
    findings: list[dict[str, str]] = []

    env = str(data.get("env", "development")).lower()
    if env != "production":
        findings.append(_finding(
            "MS-001", "CRITICAL", "env",
            f"Meilisearch env is '{env}'; development mode disables mandatory master_key enforcement and exposes the mini-dashboard.",
            'Set env = "production" in config.toml.',
        ))

    mk = str(data.get("master_key", "")).strip()
    if not mk:
        findings.append(_finding(
            "MS-001", "CRITICAL", "master_key",
            "master_key is missing or empty.",
            "Provide a >= 16-byte cryptographically random master_key (prefer MEILI_MASTER_KEY env var).",
        ))
    elif not (mk.startswith("${") and mk.endswith("}")):
        if len(mk.encode("utf-8")) < 16 or mk.lower() in WEAK_KEYS:
            findings.append(_finding(
                "MS-002", "CRITICAL", "master_key",
                "master_key is shorter than 16 bytes or matches a known weak/placeholder key.",
                "Generate at least 32 random bytes (e.g., openssl rand -base64 32).",
            ))

    http_addr = str(data.get("http_addr", "localhost:7700")).strip()
    cert = str(data.get("ssl_cert_path", "")).strip()
    key = str(data.get("ssl_key_path", "")).strip()
    is_public = not _is_loopback_addr(http_addr)
    if is_public and not (cert and key):
        findings.append(_finding(
            "MS-003", "HIGH", "http_addr",
            f"http_addr '{http_addr}' binds all interfaces without ssl_cert_path and ssl_key_path.",
            "Bind to 127.0.0.1:7700 behind a TLS reverse proxy or configure both ssl_cert_path and ssl_key_path.",
        ))

    if bool(cert) != bool(key):
        findings.append(_finding(
            "MS-004", "HIGH", "ssl_cert_path/ssl_key_path",
            "Partial TLS configuration: only one of ssl_cert_path or ssl_key_path is set.",
            "Configure both ssl_cert_path and ssl_key_path together.",
        ))

    log_level = str(data.get("log_level", "INFO")).upper()
    if log_level in {"DEBUG", "TRACE"}:
        findings.append(_finding(
            "MS-005", "MEDIUM", "log_level",
            f"log_level is '{log_level}', which may log sensitive query terms or document fields.",
            'Set log_level = "INFO" or "WARN" in production.',
        ))

    if data.get("no_analytics") is not True:
        findings.append(_finding(
            "MS-006", "MEDIUM", "no_analytics",
            "no_analytics is false or omitted; Meilisearch sends usage telemetry by default.",
            "Set no_analytics = true for privacy-sensitive deployments.",
        ))

    payload_limit = _parse_bytes(data.get("http_payload_size_limit", "100 MiB"))
    if payload_limit is not None and payload_limit > 100 * 1024 * 1024:
        findings.append(_finding(
            "MS-006", "MEDIUM", "http_payload_size_limit",
            f"http_payload_size_limit ({payload_limit} bytes) exceeds 100 MiB, increasing memory DoS exposure.",
            "Keep http_payload_size_limit <= 100 MiB.",
        ))

    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - counts["CRITICAL"] * 25 - counts["HIGH"] * 12 - counts["MEDIUM"] * 6 - counts["LOW"] * 2)
    return {"score": score, "counts": counts, "findings": findings}


VULN_TOML = """env = "development"
master_key = "shortkey"
http_addr = "0.0.0.0:7700"
log_level = "DEBUG"
no_analytics = false
http_payload_size_limit = "500 MiB"
"""

HARDENED_TOML = """env = "production"
master_key = "${MEILI_MASTER_KEY}"
http_addr = "127.0.0.1:7700"
ssl_cert_path = "/etc/meili/fullchain.pem"
ssl_key_path = "/etc/meili/privkey.pem"
log_level = "INFO"
no_analytics = true
http_payload_size_limit = "50 MiB"
"""


def run_self_test() -> None:
    r_v = audit_toml(VULN_TOML)
    assert r_v["counts"]["CRITICAL"] == 2, r_v
    assert r_v["counts"]["HIGH"] == 1, r_v
    assert r_v["counts"]["MEDIUM"] == 3, r_v

    r_h = audit_toml(HARDENED_TOML)
    assert len(r_h["findings"]) == 0, r_h
    assert r_h["score"] == 100, r_h

    r_partial = audit_toml('env = "production"\nmaster_key = "${MEILI_MASTER_KEY}"\nssl_cert_path = "/a.pem"\nno_analytics = true\n')
    assert any(f["rule_id"] == "MS-004" for f in r_partial["findings"]), r_partial
    print("[PASS] Meilisearch config.toml auditor self-test (3/3 assertions)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit Meilisearch config.toml for security misconfigurations.")
    ap.add_argument("config", nargs="?", help="Path to config.toml")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.config:
        ap.error("Provide path to config.toml or --self-test")
    res = audit_toml(Path(args.config).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Meilisearch Security Score: {res['score']}/100 | Counts: {res['counts']}")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
    sys.exit(1 if res["counts"]["CRITICAL"] > 0 else 0)


if __name__ == "__main__":
    main()
