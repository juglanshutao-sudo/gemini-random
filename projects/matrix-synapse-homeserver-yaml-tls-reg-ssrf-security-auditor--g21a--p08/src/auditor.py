"""Matrix Synapse homeserver.yaml Security Auditor CLI (Text/JSON/SARIF 2.1.0)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import yaml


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


def audit_synapse_yaml(text: str) -> list[dict]:
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        return []
    findings: list[dict] = []

    if data.get("enable_registration") is True and data.get("enable_registration_without_verification") is True:
        findings.append({"rule_id": "SYN-AUTH-001", "severity": "CRITICAL", "line": 1,
                         "message": "enable_registration=true with enable_registration_without_verification=true allows open bot/spam signups."})
    if data.get("federation_verify_certificates") is False:
        findings.append({"rule_id": "SYN-TLS-001", "severity": "CRITICAL", "line": 1,
                         "message": "federation_verify_certificates=false disables TLS verification for Matrix federation."})
    if data.get("url_preview_enabled") is True and not data.get("url_preview_ip_range_blacklist"):
        findings.append({"rule_id": "SYN-SSRF-001", "severity": "HIGH", "line": 1,
                         "message": "url_preview_enabled=true without url_preview_ip_range_blacklist enables SSRF to RFC1918/metadata IPs."})
    for key, rid in [("macaroon_secret_key", "SYN-CRED-001"), ("registration_shared_secret", "SYN-CRED-002")]:
        val = data.get(key)
        if isinstance(val, str) and len(val) < 16:
            findings.append({"rule_id": rid, "severity": "HIGH", "line": 1,
                             "message": f"{key} is shorter than 16 characters (weak token signing secret)."})
    for lidx, lst in enumerate(data.get("listeners") or []):
        if isinstance(lst, dict):
            binds = lst.get("bind_addresses") or []
            if lst.get("tls") is False and any(b in ("0.0.0.0", "::") for b in binds):
                findings.append({"rule_id": "SYN-NET-001", "severity": "MEDIUM", "line": 1,
                                 "message": f"listeners[{lidx}]: binds wildcard address without TLS (ensure reverse proxy isolation)."})
    return findings


def main():
    ap = argparse.ArgumentParser(description="Matrix Synapse homeserver.yaml Security Auditor")
    ap.add_argument("path")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    args = ap.parse_args()
    findings = audit_synapse_yaml(Path(args.path).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("matrix-synapse-auditor", findings, args.path), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']}: {f['message']}")


if __name__ == "__main__":
    main()
