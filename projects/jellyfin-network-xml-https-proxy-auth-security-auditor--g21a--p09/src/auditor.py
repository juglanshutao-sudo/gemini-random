#!/usr/bin/env python3
"""Offline defensive Jellyfin network.xml security auditor (V2)."""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def _local_name(tag: str) -> str:
    return tag.split("}", 1)[-1].lower()


def _find_ci(root: ET.Element, name: str) -> ET.Element | None:
    target = name.lower()
    for child in root:
        if _local_name(child.tag) == target:
            return child
    return None


def _is_broad_proxy(entry: str) -> bool:
    t = entry.strip()
    if not t:
        return False
    try:
        net = ipaddress.ip_network(t, strict=False)
        if net.prefixlen <= 7:
            return True
        if net.is_unspecified:
            return True
        if net.version == 4 and net.prefixlen <= 8 and net.is_private:
            return True
    except ValueError:
        pass
    return False


def audit_jellyfin_network_xml(xml_text: str) -> list[dict]:
    if re.search(r"<!\s*(DOCTYPE|ENTITY)\b", xml_text, re.I):
        return [{"id": "JF-XML-001", "severity": "CRITICAL", "line": 1, "message": "XML contains DOCTYPE/ENTITY declaration (XXE risk rejected)."}]
    root = ET.fromstring(xml_text)
    findings: list[dict] = []

    def txt(tag: str) -> str:
        el = _find_ci(root, tag)
        return (el.text or "").strip().lower() if el is not None else ""

    remote = txt("EnableRemoteAccess") == "true"
    req_https = txt("RequireHttps") == "true"
    en_https = txt("EnableHttps") == "true"

    kp_el = _find_ci(root, "KnownProxies")
    proxies = [(c.text or "").strip() for c in (list(kp_el) if kp_el is not None else []) if (c.text or "").strip()]
    has_safe_proxy = bool(proxies) and not any(_is_broad_proxy(p) for p in proxies)

    if remote and not req_https:
        findings.append({"id": "JF-TLS-001", "severity": "HIGH", "line": 1, "message": "EnableRemoteAccess is true while RequireHttps is false."})
    if remote and not en_https and not has_safe_proxy:
        findings.append({"id": "JF-TLS-002", "severity": "HIGH", "line": 1, "message": "EnableRemoteAccess is true without EnableHttps or safe KnownProxies reverse proxy."})
    for p in proxies:
        if _is_broad_proxy(p):
            findings.append({"id": "JF-PROXY-001", "severity": "CRITICAL", "line": 1, "message": f"KnownProxies trusts overly broad network: {p}."})

    if txt("EnableMetrics") == "true":
        findings.append({"id": "JF-INFO-001", "severity": "MEDIUM", "line": 1, "message": "EnableMetrics is true; restrict /metrics at reverse proxy."})

    rf_el = _find_ci(root, "RemoteIPFilter")
    rf_entries = [(c.text or "").strip() for c in (list(rf_el) if rf_el is not None else []) if (c.text or "").strip()]
    if remote and not rf_entries:
        findings.append({"id": "JF-NET-002", "severity": "LOW", "line": 1, "message": "RemoteIPFilter is empty while remote access is enabled."})
    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="Offline Jellyfin network.xml security auditor")
    ap.add_argument("config", help="Path to network.xml")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    ap.add_argument("--fail-on", choices=("LOW", "MEDIUM", "HIGH", "CRITICAL"), default=None)
    args = ap.parse_args()
    try:
        text = Path(args.config).read_text(encoding="utf-8")
        findings = audit_jellyfin_network_xml(text)
    except (OSError, ET.ParseError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        sys.exit(2)
    if args.format == "json":
        print(json.dumps({"findings": findings}, indent=2))
    elif args.format == "sarif":
        sarif = {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "jellyfin-network-auditor"}}, "results": [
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
