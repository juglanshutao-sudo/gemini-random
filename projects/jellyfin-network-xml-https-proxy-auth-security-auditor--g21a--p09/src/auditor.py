"""Jellyfin network.xml Security Auditor CLI (Text/JSON/SARIF 2.1.0)."""
from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path


def to_sarif(tool_name: str, findings: list[dict], target: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                    "message": {"text": f["message"]},
                    "locations": [{"physicalLocation": {"artifactLocation": {"uri": target}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}],
                }
                for f in findings
            ],
        }],
    }


def _txt(root: ET.Element, tag: str) -> str:
    el = root.find(tag)
    return (el.text or "").strip() if el is not None else ""


def audit_jellyfin_network_xml(text: str) -> list[dict]:
    root = ET.fromstring(text)
    findings: list[dict] = []

    remote = _txt(root, "EnableRemoteAccess").lower() == "true"
    req_https = _txt(root, "RequireHttps").lower() == "true"
    en_https = _txt(root, "EnableHttps").lower() == "true"
    if remote and not req_https:
        findings.append({"rule_id": "JF-TLS-001", "severity": "HIGH", "line": 1,
                         "message": "EnableRemoteAccess=true with RequireHttps=false allows unencrypted remote media/auth sessions."})
    if req_https and not en_https:
        findings.append({"rule_id": "JF-TLS-002", "severity": "MEDIUM", "line": 1,
                         "message": "RequireHttps=true but EnableHttps=false (verify TLS termination at trusted reverse proxy)."})
    if _txt(root, "EnableUPnP").lower() == "true":
        findings.append({"rule_id": "JF-NET-001", "severity": "MEDIUM", "line": 1,
                         "message": "EnableUPnP=true automatically opens router ports to the public internet."})
    kp = root.find("KnownProxies")
    if kp is not None:
        proxies = [(c.text or "").strip() for c in kp]
        if any(p in ("*", "0.0.0.0/0", "::/0") for p in proxies):
            findings.append({"rule_id": "JF-PROXY-001", "severity": "CRITICAL", "line": 1,
                             "message": f"KnownProxies contains wildcard ({proxies}), allowing X-Forwarded-For IP spoofing."})
    if _txt(root, "IsRemoteIPFilterBlacklist").lower() == "false":
        filt = root.find("RemoteIPFilter")
        if filt is None or len(list(filt)) == 0:
            findings.append({"rule_id": "JF-NET-002", "severity": "LOW", "line": 1,
                             "message": "RemoteIPFilter allowlist mode enabled with empty list."})
    return findings


def main():
    ap = argparse.ArgumentParser(description="Jellyfin network.xml Security Auditor")
    ap.add_argument("path")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    args = ap.parse_args()
    findings = audit_jellyfin_network_xml(Path(args.path).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("jellyfin-network-auditor", findings, args.path), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']}: {f['message']}")


if __name__ == "__main__":
    main()
