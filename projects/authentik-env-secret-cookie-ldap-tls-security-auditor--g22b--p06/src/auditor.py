#!/usr/bin/env python3
"""Offline defensive Authentik .env security auditor."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def _parse_env(text: str) -> dict[str, tuple[str, int]]:
    out = {}
    for idx, line in enumerate(text.splitlines(), start=1):
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        out[k.strip().upper()] = (v.strip().strip("'\""), idx)
    return out


def audit_authentik_env(text: str) -> list[dict]:
    env = _parse_env(text)
    findings: list[dict] = []
    sk, ln = env.get("AUTHENTIK_SECRET_KEY", ("", 1))
    if len(sk) < 32 or sk.lower() in ("changeme", "secret", "authentik"):
        findings.append({"id": "AK-CRYPTO-001", "severity": "CRITICAL", "line": ln, "message": "AUTHENTIK_SECRET_KEY is missing, weak, or shorter than 32 chars."})
    dbg, ln = env.get("AUTHENTIK_DEBUG", ("", 1))
    if dbg.lower() in ("true", "1", "yes"):
        findings.append({"id": "AK-DEBUG-001", "severity": "HIGH", "line": ln, "message": "AUTHENTIK_DEBUG is enabled in production."})
    pg_pass, ln = env.get("AUTHENTIK_POSTGRESQL__PASSWORD", ("", 1))
    if pg_pass and (len(pg_pass) < 12 or pg_pass.lower() in ("postgres", "password", "authentik")):
        findings.append({"id": "AK-DB-001", "severity": "HIGH", "line": ln, "message": "AUTHENTIK_POSTGRESQL__PASSWORD is weak or default."})
    pg_ssl, ln = env.get("AUTHENTIK_POSTGRESQL__SSLMODE", ("", 1))
    if pg_ssl.lower() == "disable":
        findings.append({"id": "AK-TLS-001", "severity": "MEDIUM", "line": ln, "message": "AUTHENTIK_POSTGRESQL__SSLMODE is disable."})
    listen, ln = env.get("AUTHENTIK_LISTEN__HTTP", ("", 1))
    if listen.startswith("0.0.0.0:"):
        findings.append({"id": "AK-NET-001", "severity": "MEDIUM", "line": ln, "message": "AUTHENTIK_LISTEN__HTTP binds wildcard 0.0.0.0."})
    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="Offline Authentik .env security auditor")
    ap.add_argument("config")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    ap.add_argument("--fail-on", choices=("LOW", "MEDIUM", "HIGH", "CRITICAL"), default=None)
    args = ap.parse_args()
    findings = audit_authentik_env(Path(args.config).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps({"findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps({"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "authentik-auditor"}}, "results": [{"ruleId": f["id"], "message": {"text": f["message"]}} for f in findings]}]}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']} (line {f['line']}): {f['message']}")
    if args.fail_on and any(RANK[f["severity"]] >= RANK[args.fail_on] for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
