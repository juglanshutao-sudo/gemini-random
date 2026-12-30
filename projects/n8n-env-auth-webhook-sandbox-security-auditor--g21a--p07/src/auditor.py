"""n8n .env / config.json Security Auditor CLI (Text/JSON/SARIF 2.1.0)."""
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


def _parse_env(text: str) -> dict[str, tuple[str, int]]:
    s = text.strip()
    if s.startswith("{"):
        return {k.upper(): (str(v).strip(), 1) for k, v in json.loads(s).items() if v is not None}
    out: dict[str, tuple[str, int]] = {}
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        k, v = line.split("=", 1)
        v = v.strip().strip("'\"")
        out[k.strip().upper()] = (v, idx)
    return out


def audit_n8n_config(text: str) -> list[dict]:
    cfg = _parse_env(text)
    findings: list[dict] = []

    if "N8N_SECURE_COOKIE" in cfg and cfg["N8N_SECURE_COOKIE"][0].lower() in ("false", "0"):
        findings.append({"rule_id": "N8N-AUTH-001", "severity": "HIGH", "line": cfg["N8N_SECURE_COOKIE"][1],
                         "message": "N8N_SECURE_COOKIE=false permits session cookies over plaintext HTTP."})
    if "N8N_PROTOCOL" in cfg and cfg["N8N_PROTOCOL"][0].lower() == "http":
        findings.append({"rule_id": "N8N-TLS-001", "severity": "HIGH", "line": cfg["N8N_PROTOCOL"][1],
                         "message": "N8N_PROTOCOL=http serves workflow editor and webhooks without TLS."})
    if "WEBHOOK_URL" in cfg and cfg["WEBHOOK_URL"][0].lower().startswith("http://"):
        findings.append({"rule_id": "N8N-TLS-002", "severity": "HIGH", "line": cfg["WEBHOOK_URL"][1],
                         "message": f"WEBHOOK_URL uses plaintext http:// ({cfg['WEBHOOK_URL'][0]})."})
    if "NODE_FUNCTION_ALLOW_EXTERNAL" in cfg and "*" in cfg["NODE_FUNCTION_ALLOW_EXTERNAL"][0]:
        findings.append({"rule_id": "N8N-EXEC-001", "severity": "CRITICAL", "line": cfg["NODE_FUNCTION_ALLOW_EXTERNAL"][1],
                         "message": "NODE_FUNCTION_ALLOW_EXTERNAL=* allows Code nodes to import arbitrary external npm packages."})
    if "N8N_BLOCK_ENV_ACCESS_IN_NODE" in cfg and cfg["N8N_BLOCK_ENV_ACCESS_IN_NODE"][0].lower() in ("false", "0"):
        findings.append({"rule_id": "N8N-CRED-001", "severity": "HIGH", "line": cfg["N8N_BLOCK_ENV_ACCESS_IN_NODE"][1],
                         "message": "N8N_BLOCK_ENV_ACCESS_IN_NODE=false exposes process.env secrets to workflow expressions/code nodes."})
    if "N8N_ENCRYPTION_KEY" in cfg and len(cfg["N8N_ENCRYPTION_KEY"][0]) < 16:
        findings.append({"rule_id": "N8N-CRED-002", "severity": "HIGH", "line": cfg["N8N_ENCRYPTION_KEY"][1],
                         "message": "N8N_ENCRYPTION_KEY is too short (< 16 chars) to securely encrypt stored credentials."})
    return findings


def main():
    ap = argparse.ArgumentParser(description="n8n .env / config.json Security Auditor")
    ap.add_argument("path")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    args = ap.parse_args()
    findings = audit_n8n_config(Path(args.path).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("n8n-env-auditor", findings, args.path), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")


if __name__ == "__main__":
    main()
