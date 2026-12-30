"""Zabbix Server zabbix_server.conf Security Auditor CLI (Text/JSON/SARIF 2.1.0)."""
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


def _parse_zabbix_conf(text: str) -> dict[str, tuple[str, int]]:
    cfg: dict[str, tuple[str, int]] = {}
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        cfg[k.strip()] = (v.strip(), idx)
    return cfg


def audit_zabbix_conf(text: str) -> list[dict]:
    cfg = _parse_zabbix_conf(text)
    findings: list[dict] = []

    if "AllowRoot" in cfg and cfg["AllowRoot"][0] == "1":
        findings.append({"rule_id": "ZBX-PRIV-001", "severity": "CRITICAL", "line": cfg["AllowRoot"][1],
                         "message": "AllowRoot=1 allows Zabbix Server to run as root."})

    if "EnableGlobalScripts" in cfg and cfg["EnableGlobalScripts"][0] == "1":
        findings.append({"rule_id": "ZBX-RCE-001", "severity": "HIGH", "line": cfg["EnableGlobalScripts"][1],
                         "message": "EnableGlobalScripts=1 enables global script execution on Zabbix Server (default hardened to 0 in Zabbix 7.0+)."})

    if "DBPassword" in cfg:
        pw, ln = cfg["DBPassword"]
        if pw and len(pw) < 12:
            findings.append({"rule_id": "ZBX-CRED-001", "severity": "HIGH", "line": ln,
                             "message": "DBPassword is a weak short plaintext password (< 12 chars); prefer Vault or strong secret."})

    db_tls, ln = cfg.get("DBTLSConnect", ("", 1))
    if db_tls.lower() not in ("required", "verify_ca", "verify_full"):
        findings.append({"rule_id": "ZBX-TLS-001", "severity": "HIGH", "line": ln,
                         "message": "DBTLSConnect is not set to required/verify_ca/verify_full (database traffic unencrypted)."})

    if "ListenIP" in cfg and cfg["ListenIP"][0] in ("0.0.0.0", "::"):
        findings.append({"rule_id": "ZBX-NET-001", "severity": "MEDIUM", "line": cfg["ListenIP"][1],
                         "message": f"ListenIP={cfg['ListenIP'][0]} binds all interfaces without interface restriction."})

    if "TLSCipherAll" in cfg and any(w in cfg["TLSCipherAll"][0].upper() for w in ("RC4", "NULL", "MD5", "DES", "EXPORT")):
        findings.append({"rule_id": "ZBX-TLS-002", "severity": "HIGH", "line": cfg["TLSCipherAll"][1],
                         "message": f"TLSCipherAll contains weak cipher suite ({cfg['TLSCipherAll'][0]})."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="Zabbix Server zabbix_server.conf Security Auditor")
    ap.add_argument("path")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    args = ap.parse_args()
    findings = audit_zabbix_conf(Path(args.path).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("zabbix-server-auditor", findings, args.path), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")


if __name__ == "__main__":
    main()
