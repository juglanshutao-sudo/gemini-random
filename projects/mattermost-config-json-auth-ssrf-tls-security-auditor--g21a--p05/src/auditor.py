"""Mattermost config.json Security Auditor CLI (Text/JSON/SARIF 2.1.0)."""
from __future__ import annotations

import argparse
import json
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


def audit_mattermost_config(text: str) -> list[dict]:
    data = json.loads(text)
    if not isinstance(data, dict):
        return []
    findings: list[dict] = []
    svc = data.get("ServiceSettings") or {}
    if isinstance(svc, dict):
        if str(svc.get("SiteURL", "")).lower().startswith("http://"):
            findings.append({"rule_id": "MM-TLS-001", "severity": "HIGH", "line": 1,
                             "message": f"ServiceSettings.SiteURL uses plaintext http:// ({svc['SiteURL']})."})
        if svc.get("EnableInsecureOutgoingConnections") is True:
            findings.append({"rule_id": "MM-TLS-002", "severity": "HIGH", "line": 1,
                             "message": "EnableInsecureOutgoingConnections=true disables TLS verification for outbound webhooks/integrations."})
        if svc.get("EnableDeveloper") is True:
            findings.append({"rule_id": "MM-DBG-001", "severity": "MEDIUM", "line": 1,
                             "message": "EnableDeveloper=true exposes developer debugging endpoints in production."})
        ssrf_allow = str(svc.get("AllowedUntrustedInternalConnections", "")).strip()
        if ssrf_allow and any(t in ssrf_allow for t in ("169.254.169.254", "127.0.0.1", "localhost", "0.0.0.0/0", "10.0.0.0/8")):
            findings.append({"rule_id": "MM-SSRF-001", "severity": "CRITICAL", "line": 1,
                             "message": f"AllowedUntrustedInternalConnections permits sensitive internal/metadata range ({ssrf_allow})."})
    team = data.get("TeamSettings") or {}
    if isinstance(team, dict) and team.get("EnableOpenServer") is True:
        findings.append({"rule_id": "MM-AUTH-001", "severity": "HIGH", "line": 1,
                         "message": "TeamSettings.EnableOpenServer=true permits uninvited public account creation."})
    pw = data.get("PasswordSettings") or {}
    if isinstance(pw, dict):
        min_len = pw.get("MinimumLength", 8)
        if isinstance(min_len, int) and min_len < 10:
            findings.append({"rule_id": "MM-AUTH-002", "severity": "MEDIUM", "line": 1,
                             "message": f"PasswordSettings.MinimumLength={min_len} is below hardened 10+ char threshold."})
    return findings


def main():
    ap = argparse.ArgumentParser(description="Mattermost config.json Security Auditor")
    ap.add_argument("path")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    args = ap.parse_args()
    findings = audit_mattermost_config(Path(args.path).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("mattermost-config-auditor", findings, args.path), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']}: {f['message']}")


if __name__ == "__main__":
    main()
