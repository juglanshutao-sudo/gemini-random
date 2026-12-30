"""Nextcloud config.php Security Auditor CLI (Text/JSON/SARIF 2.1.0)."""
from __future__ import annotations

import argparse
import json
import re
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


def audit_nextcloud_config(text: str) -> list[dict]:
    findings: list[dict] = []

    # Strip // and # line comments and /* */ block comments
    cleaned = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    lines = cleaned.splitlines()

    def find_kv(key: str) -> tuple[str | None, int]:
        pat = re.compile(rf"""['"]{re.escape(key)}['"]\s*=>\s*([^,\n]+?)(?:,|\s*$)""")
        for idx, raw in enumerate(lines, 1):
            line = re.sub(r"(?<!:)//.*$", "", raw).strip()
            m = pat.search(line)
            if m:
                return m.group(1).strip().strip("'\""), idx
        return None, 1

    # trusted_domains wildcard check
    td_match = re.search(r"""['"]trusted_domains['"]\s*=>\s*(?:array\s*\(|\[)(.*?)(?:\)|\])""", cleaned, flags=re.S)
    if td_match:
        block = td_match.group(1)
        if re.search(r"""['"]\*['"]""", block) or re.search(r"""['"]0\.0\.0\.0['"]""", block):
            findings.append({"rule_id": "NC-HOST-001", "severity": "CRITICAL", "line": 1,
                             "message": "trusted_domains contains wildcard '*' or '0.0.0.0', enabling Host header poisoning."})

    dbg, ln = find_kv("debug")
    if dbg and dbg.lower() == "true":
        findings.append({"rule_id": "NC-DBG-001", "severity": "HIGH", "line": ln,
                         "message": "debug => true exposes stack traces and internal state in production."})

    local_ssrf, ln = find_kv("allow_local_remote_servers")
    if local_ssrf and local_ssrf.lower() == "true":
        findings.append({"rule_id": "NC-SSRF-001", "severity": "CRITICAL", "line": ln,
                         "message": "allow_local_remote_servers => true permits SSRF to localhost/RFC1918/metadata endpoints."})

    proto, ln = find_kv("overwriteprotocol")
    if not proto or proto.lower() != "https":
        findings.append({"rule_id": "NC-TLS-001", "severity": "MEDIUM", "line": ln,
                         "message": "overwriteprotocol is not set to 'https' (risk of mixed-content / HTTP downgrade behind reverse proxy)."})

    for secret_key, rid in [("dbpassword", "NC-CRED-001"), ("mail_smtppassword", "NC-CRED-002")]:
        val, ln = find_kv(secret_key)
        if val is not None and val != "" and not val.startswith("getenv(") and len(val) < 12:
            findings.append({"rule_id": rid, "severity": "HIGH", "line": ln,
                             "message": f"{secret_key} is a weak short plaintext password (< 12 chars)."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="Nextcloud config.php Security Auditor")
    ap.add_argument("path")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    args = ap.parse_args()
    findings = audit_nextcloud_config(Path(args.path).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("nextcloud-config-auditor", findings, args.path), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")


if __name__ == "__main__":
    main()
