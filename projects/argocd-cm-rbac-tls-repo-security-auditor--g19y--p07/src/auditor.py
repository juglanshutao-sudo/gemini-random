"""Argo CD argocd-cm / argocd-rbac-cm YAML Security Auditor."""
from __future__ import annotations

import argparse
import json
import re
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



def audit_argocd_yaml(text: str) -> list[dict]:
    docs = [d for d in yaml.safe_load_all(text) if isinstance(d, dict)]
    findings: list[dict] = []
    for doc in docs:
        meta = doc.get("metadata") or {}
        name = str(meta.get("name", ""))
        data = doc.get("data") or {}
        if not isinstance(data, dict):
            continue

        if str(data.get("users.anonymous.enabled", "false")).strip().lower() == "true":
            findings.append({"rule_id": "ARGOCD-AUTH-001", "severity": "CRITICAL", "line": 1,
                              "message": "users.anonymous.enabled is true; unauthenticated access allowed."})

        if str(data.get("admin.enabled", "true")).strip().lower() == "true" and name == "argocd-cm":
            findings.append({"rule_id": "ARGOCD-AUTH-002", "severity": "HIGH", "line": 1,
                              "message": "Built-in local admin account is enabled (set admin.enabled: 'false' after SSO setup)."})

        if str(data.get("server.insecure", "false")).strip().lower() == "true":
            findings.append({"rule_id": "ARGOCD-TLS-001", "severity": "HIGH", "line": 1,
                              "message": "server.insecure is true; Argo CD API server runs without TLS."})

        if str(data.get("exec.enabled", "false")).strip().lower() == "true":
            findings.append({"rule_id": "ARGOCD-EXEC-001", "severity": "HIGH", "line": 1,
                              "message": "exec.enabled is true; web terminal pod exec increases blast radius."})

        pol_def = str(data.get("policy.default", "")).strip().lower()
        if pol_def == "role:admin":
            findings.append({"rule_id": "ARGOCD-RBAC-001", "severity": "CRITICAL", "line": 1,
                              "message": "policy.default is set to role:admin; every authenticated user gets full cluster admin."})

        pol_csv = str(data.get("policy.csv", ""))
        if re.search(r"p,\s*role:readonly,\s*\*,\s*\*,\s*\*,\s*allow", pol_csv, re.I):
            findings.append({"rule_id": "ARGOCD-RBAC-002", "severity": "CRITICAL", "line": 1,
                              "message": "Overly permissive wildcard allow rule assigned to role:readonly in policy.csv."})

        url = str(data.get("url", "")).strip()
        if url.startswith("http://"):
            findings.append({"rule_id": "ARGOCD-URL-001", "severity": "HIGH", "line": 1,
                              "message": "Argo CD external url uses plaintext http://."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="Argo CD ConfigMap Security Auditor")
    ap.add_argument("file")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    args = ap.parse_args()
    findings = audit_argocd_yaml(Path(args.file).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("argocd-security-auditor", findings, args.file), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']}: {f['message']}")


if __name__ == "__main__":
    main()
