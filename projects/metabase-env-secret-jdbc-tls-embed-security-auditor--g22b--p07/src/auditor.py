#!/usr/bin/env python3
"""Offline defensive Metabase .env / properties security auditor."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def _parse_kv(text: str) -> dict[str, tuple[str, int]]:
    out = {}
    for idx, line in enumerate(text.splitlines(), start=1):
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        out[k.strip().upper()] = (v.strip().strip("'\""), idx)
    return out


def audit_metabase_config(text: str) -> list[dict]:
    env = _parse_kv(text)
    findings: list[dict] = []
    ek, ln = env.get("MB_ENCRYPTION_SECRET_KEY", ("", 1))
    if len(ek) < 16:
        findings.append({"id": "MB-CRYPTO-001", "severity": "CRITICAL", "line": ln, "message": "MB_ENCRYPTION_SECRET_KEY is missing or < 16 chars."})
    host, ln = env.get("MB_JETTY_HOST", ("", 1))
    ssl, _ = env.get("MB_JETTY_SSL", ("false", 1))
    if host in ("0.0.0.0", "::") and ssl.lower() != "true":
        findings.append({"id": "MB-TLS-001", "severity": "HIGH", "line": ln, "message": "MB_JETTY_HOST binds wildcard without MB_JETTY_SSL=true."})
    uri, ln = env.get("MB_DB_CONNECTION_URI", ("", 1))
    if uri and "sslmode=disable" in uri.lower():
        findings.append({"id": "MB-DB-001", "severity": "HIGH", "line": ln, "message": "MB_DB_CONNECTION_URI explicitly disables TLS (sslmode=disable)."})
    if env.get("MB_ENABLE_PUBLIC_SHARING", ("", 1))[0].lower() == "true":
        findings.append({"id": "MB-AUTH-001", "severity": "MEDIUM", "line": env["MB_ENABLE_PUBLIC_SHARING"][1], "message": "MB_ENABLE_PUBLIC_SHARING is enabled."})
    if env.get("MB_PASSWORD_COMPLEXITY", ("", 1))[0].lower() == "weak":
        findings.append({"id": "MB-AUTH-002", "severity": "MEDIUM", "line": env["MB_PASSWORD_COMPLEXITY"][1], "message": "MB_PASSWORD_COMPLEXITY is set to weak."})
    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="Offline Metabase config security auditor")
    ap.add_argument("config")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    ap.add_argument("--fail-on", choices=("LOW", "MEDIUM", "HIGH", "CRITICAL"), default=None)
    args = ap.parse_args()
    findings = audit_metabase_config(Path(args.config).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps({"findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps({"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "metabase-auditor"}}, "results": [{"ruleId": f["id"], "message": {"text": f["message"]}} for f in findings]}]}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']} (line {f['line']}): {f['message']}")
    if args.fail_on and any(RANK[f["severity"]] >= RANK[args.fail_on] for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
