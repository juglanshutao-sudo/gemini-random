"""Harbor harbor.yml Security Auditor (V2 — safe bool/null handling, external_database scope, webhook/TLS)."""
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


WEAK_SUBSTRINGS = ("harbor12345", "changeme", "placeholder", "password", "root123")


def _as_bool(val, default: bool = False) -> bool:
    if isinstance(val, bool):
        return val
    if val is None:
        return default
    s = str(val).strip().lower()
    if s in ("true", "yes", "1", "on"):
        return True
    if s in ("false", "no", "0", "off", ""):
        return False
    return default


def _as_str(val) -> str:
    return "" if val is None else str(val).strip()


def _is_weak_pwd(pwd: str, min_len: int = 12) -> bool:
    low = pwd.lower()
    return len(pwd) < min_len or any(w in low for w in WEAK_SUBSTRINGS)


def audit_harbor_yaml(text: str) -> list[dict]:
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        return [{"rule_id": "HARBOR-PARSE-001", "severity": "HIGH", "line": 1, "message": "Invalid harbor.yml root mapping."}]
    findings: list[dict] = []

    https_cfg = data.get("https")
    if not isinstance(https_cfg, dict) or not _as_str(https_cfg.get("certificate")) or not _as_str(https_cfg.get("private_key")):
        findings.append({"rule_id": "HARBOR-TLS-001", "severity": "CRITICAL", "line": 1,
                          "message": "HTTPS is disabled or missing certificate/private_key in harbor.yml."})

    pwd = _as_str(data.get("harbor_admin_password"))
    if _is_weak_pwd(pwd, 12):
        findings.append({"rule_id": "HARBOR-AUTH-001", "severity": "CRITICAL", "line": 1,
                          "message": "Default, placeholder, or weak harbor_admin_password (<12 chars)."})

    int_tls = data.get("internal_tls")
    if not isinstance(int_tls, dict) or not _as_bool(int_tls.get("enabled"), False):
        findings.append({"rule_id": "HARBOR-TLS-002", "severity": "HIGH", "line": 1,
                          "message": "internal_tls.enabled is false; intra-component traffic is unencrypted."})

    # Scope DB check to active block (external_database vs local database)
    ext_db = data.get("external_database")
    db = ext_db if isinstance(ext_db, dict) else data.get("database")
    if isinstance(db, dict):
        db_pwd = _as_str(db.get("password"))
        if _is_weak_pwd(db_pwd, 10):
            findings.append({"rule_id": "HARBOR-DB-001", "severity": "HIGH", "line": 1,
                              "message": "Default or weak database password configured."})

    trivy = data.get("trivy")
    if isinstance(trivy, dict) and _as_bool(trivy.get("insecure"), False):
        findings.append({"rule_id": "HARBOR-TRIVY-001", "severity": "HIGH", "line": 1,
                          "message": "trivy.insecure is true; TLS certificate verification disabled."})

    ext_url = _as_str(data.get("external_url")).lower()
    if ext_url.startswith("http://"):
        findings.append({"rule_id": "HARBOR-URL-001", "severity": "HIGH", "line": 1,
                          "message": "external_url uses plaintext http:// instead of https://."})

    webhook = data.get("webhook")
    if isinstance(webhook, dict):
        for k, v in webhook.items():
            if _as_str(v).lower().startswith("http://"):
                findings.append({"rule_id": "HARBOR-WEBHOOK-001", "severity": "HIGH", "line": 1,
                                  "message": f"Webhook setting '{k}' uses plaintext http://."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="Harbor harbor.yml Security Auditor V2")
    ap.add_argument("file")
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
