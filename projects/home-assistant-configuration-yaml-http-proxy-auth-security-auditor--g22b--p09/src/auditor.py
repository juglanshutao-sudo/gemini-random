#!/usr/bin/env python3
"""Offline defensive Home Assistant configuration.yaml security auditor."""

from __future__ import annotations

import argparse
import ipaddress
import json
import sys
from pathlib import Path
import yaml

RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def _is_broad_cidr(entry: str) -> bool:
    try:
        net = ipaddress.ip_network(str(entry).strip(), strict=False)
        return net.prefixlen <= 8 or net.is_unspecified
    except ValueError:
        return False


def audit_ha_yaml(text: str) -> list[dict]:
    data = yaml.safe_load(text) or {}
    if not isinstance(data, dict):
        return []
    findings: list[dict] = []
    http = data.get("http") or {}
    if isinstance(http, dict):
        for tp in http.get("trusted_proxies") or []:
            if _is_broad_cidr(str(tp)):
                findings.append({"id": "HA-PROXY-001", "severity": "CRITICAL", "line": 1, "message": f"http.trusted_proxies trusts overly broad range: {tp}."})
        if http.get("ip_ban_enabled") is False:
            findings.append({"id": "HA-AUTH-001", "severity": "MEDIUM", "line": 1, "message": "http.ip_ban_enabled is disabled."})
        cors = http.get("cors_allowed_origins") or []
        if "*" in [str(c).strip() for c in cors]:
            findings.append({"id": "HA-CORS-001", "severity": "HIGH", "line": 1, "message": "http.cors_allowed_origins permits wildcard '*'."})
    ha = data.get("homeassistant") or {}
    if isinstance(ha, dict):
        for prov in ha.get("auth_providers") or []:
            if isinstance(prov, dict) and prov.get("type") == "trusted_networks" and prov.get("allow_bypass_login") is True:
                findings.append({"id": "HA-AUTH-002", "severity": "CRITICAL", "line": 1, "message": "auth_providers trusted_networks enables allow_bypass_login."})
    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="Offline Home Assistant configuration.yaml security auditor")
    ap.add_argument("config")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    ap.add_argument("--fail-on", choices=("LOW", "MEDIUM", "HIGH", "CRITICAL"), default=None)
    args = ap.parse_args()
    findings = audit_ha_yaml(Path(args.config).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps({"findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps({"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "home-assistant-auditor"}}, "results": [{"ruleId": f["id"], "message": {"text": f["message"]}} for f in findings]}]}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    if args.fail_on and any(RANK[f["severity"]] >= RANK[args.fail_on] for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
