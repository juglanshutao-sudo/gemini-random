#!/usr/bin/env python3
"""Typesense typesense-server.ini Security Auditor (stdlib configparser)."""
from __future__ import annotations
import argparse
import configparser
import re
import ipaddress
import json
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

WEAK_KEYS = {"", "xyz", "changeme", "secret", "typesense", "apikey", "password", "123456"}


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


def _finding(rule_id: str, severity: str, key: str, message: str, remediation: str) -> dict[str, str]:
    return {"rule_id": rule_id, "severity": severity, "key": key, "message": message, "remediation": remediation}


def audit_ini(raw: str) -> dict[str, Any]:
    cp = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=("#", ";"))
    has_sec = bool(re.search(r"(?im)^\s*\[server\]\s*$", raw))
    text = raw if has_sec else "[server]\n" + raw
    cp.read_string(text)
    sec_name = next((s for s in cp.sections() if s.lower() == "server"), cp.sections()[0] if cp.sections() else None)
    kv = {k.lower(): v.strip().strip('"').strip("'") for k, v in cp.items(sec_name)} if sec_name else {}

    findings: list[dict[str, str]] = []

    api_key = kv.get("api-key", "")
    if not api_key:
        findings.append(_finding(
            "TS-001", "CRITICAL", "api-key",
            "Missing api-key in typesense-server.ini.",
            "Set a cryptographically random >= 32-char api-key (or inject via TYPESENSE_API_KEY).",
        ))
    elif not (api_key.startswith("${") and api_key.endswith("}")):
        if len(api_key) < 16 or api_key.lower() in WEAK_KEYS or len(set(api_key)) < 4:
            findings.append(_finding(
                "TS-001", "CRITICAL", "api-key",
                "Weak, short (<16 chars), or low-entropy Typesense api-key detected.",
                "Rotate to a high-entropy 32+ character key.",
            ))

    api_addr = kv.get("api-address", "0.0.0.0")
    cert = kv.get("ssl-certificate", "")
    key = kv.get("ssl-certificate-key", "")
    if not is_loopback(api_addr) and not (cert and key):
        findings.append(_finding(
            "TS-002", "CRITICAL", "api-address",
            f"Non-loopback api-address '{api_addr}' configured without ssl-certificate and ssl-certificate-key.",
            "Enable native TLS or bind api-address = 127.0.0.1 behind a TLS reverse proxy.",
        ))
    if bool(cert) != bool(key):
        findings.append(_finding(
            "TS-003", "HIGH", "ssl-certificate/ssl-certificate-key",
            "Partial TLS configuration: only one of ssl-certificate or ssl-certificate-key is set.",
            "Configure both ssl-certificate and ssl-certificate-key.",
        ))

    if kv.get("enable-cors", "false").lower() == "true":
        cors_dom = kv.get("cors-domains", "*")
        if not cors_dom or "*" in cors_dom:
            findings.append(_finding(
                "TS-004", "HIGH", "cors-domains",
                "enable-cors is true with wildcard or unspecified cors-domains.",
                "Restrict cors-domains to explicit trusted origins.",
            ))

    if kv.get("log-level", "INFO").upper() in {"DEBUG", "TRACE"}:
        findings.append(_finding(
            "TS-005", "MEDIUM", "log-level",
            f"Verbose log-level '{kv.get('log-level')}' may leak search queries and API keys.",
            "Set log-level = INFO or WARN in production.",
        ))

    if kv.get("enable-access-logging", "false").lower() != "true":
        findings.append(_finding(
            "TS-006", "LOW", "enable-access-logging",
            "enable-access-logging is disabled.",
            "Enable access logging for production audit trails.",
        ))

    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - counts["CRITICAL"] * 25 - counts["HIGH"] * 12 - counts["MEDIUM"] * 6 - counts["LOW"] * 2)
    return {"score": score, "counts": counts, "findings": findings}


VULN_INI = """[server]
api-address = 0.0.0.0
api-port = 8108
api-key = xyz
enable-cors = true
cors-domains = *
log-level = DEBUG
enable-access-logging = false
"""

HARDENED_INI = """[server]
api-address = 127.0.0.1
api-port = 8108
api-key = ${TYPESENSE_API_KEY}
ssl-certificate = /etc/typesense/fullchain.pem
ssl-certificate-key = /etc/typesense/privkey.pem
enable-cors = true
cors-domains = https://search.corp.example.com
log-level = INFO
enable-access-logging = true
"""


def run_self_test() -> None:
    rv = audit_ini(VULN_INI)
    assert rv["counts"]["CRITICAL"] == 2, rv
    assert rv["counts"]["HIGH"] == 1, rv
    assert rv["counts"]["MEDIUM"] == 1, rv
    assert rv["counts"]["LOW"] == 1, rv

    rh = audit_ini(HARDENED_INI)
    assert len(rh["findings"]) == 0 and rh["score"] == 100, rh
    print("[PASS] Typesense INI auditor self-test (2/2 assertions)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit Typesense typesense-server.ini.")
    ap.add_argument("config", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.config:
        ap.error("Provide path to typesense-server.ini or --self-test")
    res = audit_ini(Path(args.config).read_text(encoding="utf-8"))
    print(json.dumps(res, indent=2) if args.json else f"Score: {res['score']}/100 | {res['counts']}")
    sys.exit(1 if res["counts"]["CRITICAL"] > 0 else 0)


if __name__ == "__main__":
    main()
