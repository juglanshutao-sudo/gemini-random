"""Harbor harbor.yml Security Auditor (TLS, default admin password, internal TLS, Trivy/webhook)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import yaml


def to_sarif(tool_name: str, findings: list[dict], target_path: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [
            {
                "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
                "results": [
                    {
                        "ruleId": f["rule_id"],
                        "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                        "message": {"text": f["message"]},
                        "locations": [
                            {
                                "physicalLocation": {
                                    "artifactLocation": {"uri": target_path},
                                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                                }
                            }
                        ],
                    }
                    for f in findings
                ],
            }
        ],
    }


WEAK_PASSWORDS = {"harbor12345", "admin", "password", "changeme", "root123", "123456", ""}


def audit_harbor_yaml(text: str) -> list[dict]:
    data = yaml.safe_load(text) or {}
    if not isinstance(data, dict):
        return [{"rule_id": "HARBOR-PARSE-001", "severity": "HIGH", "line": 1, "message": "Invalid harbor.yml root mapping."}]
    findings: list[dict] = []

    https_cfg = data.get("https")
    if not isinstance(https_cfg, dict) or not https_cfg.get("certificate") or not https_cfg.get("private_key"):
        findings.append({"rule_id": "HARBOR-TLS-001", "severity": "CRITICAL", "line": 1,
                          "message": "HTTPS is disabled or missing certificate/private_key in harbor.yml."})

    pwd = str(data.get("harbor_admin_password", "")).strip()
    if pwd.lower() in WEAK_PASSWORDS or len(pwd) < 12:
        findings.append({"rule_id": "HARBOR-AUTH-001", "severity": "CRITICAL", "line": 1,
                          "message": "Default or weak harbor_admin_password (<12 chars or Harbor12345)."})

    int_tls = data.get("internal_tls") or {}
    if not isinstance(int_tls, dict) or not bool(int_tls.get("enabled", False)):
        findings.append({"rule_id": "HARBOR-TLS-002", "severity": "HIGH", "line": 1,
                          "message": "internal_tls.enabled is false; intra-component traffic is unencrypted."})

    db = data.get("database") or {}
    if isinstance(db, dict):
        db_pwd = str(db.get("password", "")).strip()
        if db_pwd.lower() in {"root123", "postgres", "password", ""} or len(db_pwd) < 10:
            findings.append({"rule_id": "HARBOR-DB-001", "severity": "HIGH", "line": 1,
                              "message": "Default or weak database.password configured."})

    trivy = data.get("trivy") or {}
    if isinstance(trivy, dict) and bool(trivy.get("insecure", False)):
        findings.append({"rule_id": "HARBOR-TRIVY-001", "severity": "HIGH", "line": 1,
                          "message": "trivy.insecure is true; TLS certificate verification disabled for vulnerability scanner."})

    if bool(data.get("external_url", "").startswith("http://")):
        findings.append({"rule_id": "HARBOR-URL-001", "severity": "HIGH", "line": 1,
                          "message": "external_url uses plaintext http:// instead of https://."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="Harbor harbor.yml Security Auditor")
    ap.add_argument("file", help="Path to harbor.yml")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    args = ap.parse_args()
    findings = audit_harbor_yaml(Path(args.file).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("harbor-security-auditor", findings, args.file), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']}: {f['message']}")


if __name__ == "__main__":
    main()
