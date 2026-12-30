#!/usr/bin/env python3
"""CockroachDB Startup Flags / Systemd Unit Security Auditor (stdlib only)."""
from __future__ import annotations
import argparse
import ipaddress
import json
import shlex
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


def parse_flags(raw: str) -> dict[str, list[str]]:
    """Extract CockroachDB CLI flags from shell command, systemd ExecStart, or flag file."""
    cleaned_lines = []
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.lower().startswith("execstart="):
            s = s.split("=", 1)[1].strip()
        s = s.rstrip("\\").strip()
        cleaned_lines.append(s)
    tokens = shlex.split(" ".join(cleaned_lines))
    flags: dict[str, list[str]] = {}
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.startswith("--"):
            if "=" in tok:
                k, v = tok[2:].split("=", 1)
                flags.setdefault(k.lower(), []).append(v)
            else:
                k = tok[2:].lower()
                if i + 1 < len(tokens) and not tokens[i + 1].startswith("-"):
                    flags.setdefault(k, []).append(tokens[i + 1])
                    i += 1
                else:
                    flags.setdefault(k, []).append("true")
        i += 1
    return flags


def _finding(rule_id: str, severity: str, flag: str, message: str, remediation: str) -> dict[str, str]:
    return {"rule_id": rule_id, "severity": severity, "flag": flag, "message": message, "remediation": remediation}


def audit_cockroach_flags(raw: str) -> dict[str, Any]:
    flags = parse_flags(raw)
    findings: list[dict[str, str]] = []

    has_insecure = any(v.lower() not in {"false", "0", "no", "off"} for v in flags.get("insecure", []))
    certs_dir = (flags.get("certs-dir") or [""])[-1].strip()

    if has_insecure:
        findings.append(_finding(
            "CRDB-001", "CRITICAL", "--insecure",
            "CockroachDB started with --insecure; all SQL/node traffic is unencrypted and unauthenticated.",
            "Remove --insecure and supply --certs-dir with valid CA, node, and client certificates.",
        ))
    elif not certs_dir:
        findings.append(_finding(
            "CRDB-001", "CRITICAL", "--certs-dir",
            "Missing --certs-dir without --insecure (or relying on implicit default cert path).",
            "Explicitly set --certs-dir to a hardened certificate directory (chmod 700).",
        ))

    if any(v.lower() not in {"false", "0", "no", "off"} for v in flags.get("accept-sql-without-tls", [])):
        findings.append(_finding(
            "CRDB-002", "CRITICAL", "--accept-sql-without-tls",
            "--accept-sql-without-tls permits plaintext SQL client connections.",
            "Remove --accept-sql-without-tls and enforce TLS for all SQL clients.",
        ))

    listen_addr = (flags.get("listen-addr") or ["0.0.0.0:26257"])[-1]
    if not is_loopback(listen_addr) and has_insecure:
        findings.append(_finding(
            "CRDB-003", "CRITICAL", "--listen-addr",
            f"Non-loopback --listen-addr '{listen_addr}' exposed while running --insecure.",
            "Enable TLS certificates before listening on non-loopback addresses.",
        ))

    http_addr = (flags.get("http-addr") or [listen_addr])[-1]
    if not is_loopback(http_addr) and (has_insecure or any(v.lower() not in {"false", "0", "no", "off"} for v in flags.get("unencrypted-localhost-http", []))):
        findings.append(_finding(
            "CRDB-004", "HIGH", "--http-addr",
            f"Admin UI --http-addr '{http_addr}' exposed on non-loopback interface without strict TLS.",
            "Bind --http-addr to 127.0.0.1:8080 or enforce authenticated HTTPS.",
        ))

    for store_val in flags.get("store", []):
        if "encryption-at-rest-key" in store_val and "plain:" in store_val.lower():
            findings.append(_finding(
                "CRDB-005", "HIGH", "--store",
                "Store configuration uses 'plain:' (unencrypted) encryption-at-rest setting.",
                "Use a KMS or aes-256 key file for CockroachDB encryption at rest.",
            ))

    if not flags.get("sql-audit-dir"):
        findings.append(_finding(
            "CRDB-006", "MEDIUM", "--sql-audit-dir",
            "No --sql-audit-dir configured for SQL audit logging.",
            "Configure --sql-audit-dir or log sink configuration for compliance auditing.",
        ))

    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - counts["CRITICAL"] * 25 - counts["HIGH"] * 12 - counts["MEDIUM"] * 6 - counts["LOW"] * 2)
    return {"score": score, "counts": counts, "findings": findings}


VULN_CMD = """ExecStart=/usr/local/bin/cockroach start \\
  --insecure \\
  --accept-sql-without-tls \\
  --listen-addr=0.0.0.0:26257 \\
  --http-addr=0.0.0.0:8080 \\
  --store=path=/var/lib/cockroach,encryption-at-rest-key=plain:
"""

HARDENED_CMD = """ExecStart=/usr/local/bin/cockroach start \\
  --certs-dir=/etc/cockroach/certs \\
  --listen-addr=10.0.1.5:26257 \\
  --http-addr=127.0.0.1:8080 \\
  --sql-audit-dir=/var/log/cockroach/audit \\
  --store=path=/var/lib/cockroach
"""


def run_self_test() -> None:
    rv = audit_cockroach_flags(VULN_CMD)
    assert rv["counts"]["CRITICAL"] == 3, rv
    assert rv["counts"]["HIGH"] == 2, rv
    assert rv["counts"]["MEDIUM"] == 1, rv

    rh = audit_cockroach_flags(HARDENED_CMD)
    assert len(rh["findings"]) == 0 and rh["score"] == 100, rh
    print("[PASS] CockroachDB flags auditor self-test (2/2 assertions)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit CockroachDB startup flags / systemd unit.")
    ap.add_argument("config", nargs="?", help="Path to systemd unit or flag file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.config:
        ap.error("Provide path to config file or --self-test")
    res = audit_cockroach_flags(Path(args.config).read_text(encoding="utf-8"))
    print(json.dumps(res, indent=2) if args.json else f"Score: {res['score']}/100 | {res['counts']}")
    sys.exit(1 if res["counts"]["CRITICAL"] > 0 else 0)


if __name__ == "__main__":
    main()
