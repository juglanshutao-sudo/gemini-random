#!/usr/bin/env python3
"""Offline defensive Matrix Synapse homeserver.yaml security auditor (V2)."""

from __future__ import annotations

import argparse
import ipaddress
import json
import sys
from pathlib import Path
import yaml

RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
REQUIRED_SSRF_NETS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
]


def _as_bool(val):
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        v = val.strip().lower()
        if v in ("true", "yes", "1"):
            return True
        if v in ("false", "no", "0"):
            return False
    return None


def _blacklist_covers_required(bl) -> bool:
    if not isinstance(bl, list) or not bl:
        return False
    nets = []
    for entry in bl:
        try:
            nets.append(ipaddress.ip_network(str(entry).strip(), strict=False))
        except ValueError:
            continue
    for req in REQUIRED_SSRF_NETS:
        if not any(n.version == req.version and req.subnet_of(n) for n in nets):
            return False
    return True


def audit_synapse_yaml(text: str) -> list[dict]:
    data = yaml.safe_load(text) or {}
    if not isinstance(data, dict):
        return [{"id": "SYN-PARSE-001", "severity": "MEDIUM", "line": 1, "message": "Top-level YAML must be a mapping."}]
    findings: list[dict] = []

    if _as_bool(data.get("enable_registration")) is True and _as_bool(data.get("enable_registration_without_verification")) is True:
        findings.append({"id": "SYN-AUTH-001", "severity": "CRITICAL", "line": 1, "message": "Open registration enabled without verification."})
    if _as_bool(data.get("federation_verify_certificates")) is False:
        findings.append({"id": "SYN-TLS-001", "severity": "HIGH", "line": 1, "message": "federation_verify_certificates is disabled."})
    if _as_bool(data.get("allow_guest_access")) is True:
        findings.append({"id": "SYN-AUTH-002", "severity": "MEDIUM", "line": 1, "message": "allow_guest_access is enabled."})
    if not _blacklist_covers_required(data.get("url_preview_ip_range_blacklist")):
        findings.append({"id": "SYN-SSRF-001", "severity": "HIGH", "line": 1, "message": "url_preview_ip_range_blacklist missing required private/loopback/link-local CIDRs."})

    mac = str(data.get("macaroon_secret_key", "") or "").strip()
    if len(mac) < 16:
        findings.append({"id": "SYN-CRYPTO-001", "severity": "CRITICAL", "line": 1, "message": "macaroon_secret_key is missing, empty, or shorter than 16 chars."})

    for lst in data.get("listeners") or []:
        if not isinstance(lst, dict):
            continue
        binds = lst.get("bind_addresses") or []
        if isinstance(binds, str):
            binds = [binds]
        is_wild = False
        for b in binds:
            try:
                if ipaddress.ip_address(str(b).strip()).is_unspecified:
                    is_wild = True
            except ValueError:
                pass
        if is_wild and _as_bool(lst.get("tls")) is not True:
            findings.append({"id": "SYN-NET-001", "severity": "MEDIUM", "line": 1, "message": "Listener binds wildcard address without TLS enabled."})
    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="Offline Matrix Synapse homeserver.yaml security auditor")
    ap.add_argument("config", help="Path to homeserver.yaml")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    ap.add_argument("--fail-on", choices=("LOW", "MEDIUM", "HIGH", "CRITICAL"), default=None)
    args = ap.parse_args()
    try:
        text = Path(args.config).read_text(encoding="utf-8")
        findings = audit_synapse_yaml(text)
    except (OSError, yaml.YAMLError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        sys.exit(2)
    if args.format == "json":
        print(json.dumps({"findings": findings}, indent=2))
    elif args.format == "sarif":
        sarif = {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "synapse-yaml-auditor"}}, "results": [
            {"ruleId": f["id"], "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
             "message": {"text": f["message"]}} for f in findings]}]}
        print(json.dumps(sarif, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    if args.fail_on and any(RANK[f["severity"]] >= RANK[args.fail_on] for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
