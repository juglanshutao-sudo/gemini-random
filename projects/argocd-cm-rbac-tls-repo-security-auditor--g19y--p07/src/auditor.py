"""Argo CD argocd-cm / argocd-rbac-cm YAML Security Auditor (V2 — ConfigMap scoping & structured CSV RBAC)."""
from __future__ import annotations

import argparse
import csv
import io
import json
from pathlib import Path
import yaml


def to_sarif(tool_name: str, findings: list[dict], target_path: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [
            {
                "tool": {"driver": {"name": tool_name, "version": "2.0.0"}},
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


MUTATING_VERBS = {"*", "create", "update", "delete", "sync", "exec", "action/*"}


def _is_truthy(val, default: bool = False) -> bool:
    if val is None:
        return default
    return str(val).strip().lower() in ("true", "yes", "1", "on")


def audit_argocd_yaml(text: str) -> list[dict]:
    docs = [d for d in yaml.safe_load_all(text) if isinstance(d, dict)]
    findings: list[dict] = []
    for doc in docs:
        kind = str(doc.get("kind", ""))
        meta = doc.get("metadata") or {}
        name = str(meta.get("name", ""))
        data = doc.get("data") or doc.get("stringData") or {}
        if not isinstance(data, dict):
            continue

        # Repo secret check
        if kind == "Secret":
            if _is_truthy(data.get("insecure"), False) or str(data.get("url", "")).strip().lower().startswith("http://"):
                findings.append({"rule_id": "ARGOCD-REPO-001", "severity": "HIGH", "line": 1,
                                  "message": f"Repository Secret '{name}' uses plaintext http:// or insecure=true."})
            continue

        if kind != "ConfigMap":
            continue

        if name in ("argocd-cm", "argocd-cmd-params-cm"):
            if _is_truthy(data.get("server.insecure"), False):
                findings.append({"rule_id": "ARGOCD-TLS-001", "severity": "HIGH", "line": 1,
                                  "message": "server.insecure is enabled; Argo CD API server runs without TLS."})

        if name == "argocd-cm":
            if _is_truthy(data.get("users.anonymous.enabled"), False):
                findings.append({"rule_id": "ARGOCD-AUTH-001", "severity": "CRITICAL", "line": 1,
                                  "message": "users.anonymous.enabled is enabled; unauthenticated access allowed."})
            if _is_truthy(data.get("admin.enabled"), True):
                findings.append({"rule_id": "ARGOCD-AUTH-002", "severity": "HIGH", "line": 1,
                                  "message": "Built-in local admin account is enabled (set admin.enabled: 'false')."})
            if _is_truthy(data.get("exec.enabled"), False):
                findings.append({"rule_id": "ARGOCD-EXEC-001", "severity": "HIGH", "line": 1,
                                  "message": "exec.enabled is true; web terminal pod exec increases blast radius."})
            url = str(data.get("url", "")).strip().lower()
            if url.startswith("http://"):
                findings.append({"rule_id": "ARGOCD-URL-001", "severity": "HIGH", "line": 1,
                                  "message": "Argo CD external url uses plaintext http://."})

        if name == "argocd-rbac-cm":
            pol_def = str(data.get("policy.default", "")).strip().lower()
            if pol_def == "role:admin":
                findings.append({"rule_id": "ARGOCD-RBAC-001", "severity": "CRITICAL", "line": 1,
                                  "message": "policy.default is set to role:admin; every authenticated user gets full cluster admin."})
            pol_csv = str(data.get("policy.csv", ""))
            for row in csv.reader(io.StringIO(pol_csv)):
                cols = [c.strip() for c in row]
                if not cols or cols[0].startswith("#"):
                    continue
                if cols[0] == "g" and len(cols) >= 3 and cols[1].lower() in ("system:authenticated", "*") and cols[2].lower() == "role:admin":
                    findings.append({"rule_id": "ARGOCD-RBAC-002", "severity": "CRITICAL", "line": 1,
                                      "message": f"Broad group '{cols[1]}' mapped to role:admin in policy.csv."})
                if cols[0] == "p" and len(cols) >= 6 and cols[1].lower() == "role:readonly" and cols[5].lower() == "allow":
                    if cols[3].lower() in MUTATING_VERBS:
                        findings.append({"rule_id": "ARGOCD-RBAC-002", "severity": "CRITICAL", "line": 1,
                                          "message": f"role:readonly granted mutating verb '{cols[3]}' on '{cols[2]}' in policy.csv."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="Argo CD ConfigMap Security Auditor V2")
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
