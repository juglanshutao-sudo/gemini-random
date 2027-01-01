"""OpenBao Secrets Server HCL/Compose Hardening Auditor (CVE-2026-104088)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any, Dict, List, Tuple

TOOL_NAME = "openbao-auditor"
TOOL_VERSION = "1.0.0"
INFO_URI = "https://nvd.nist.gov/vuln/detail/CVE-2026-104088"


def parse_semver(tag: str) -> Tuple[int, int, int] | None:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", tag)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def strip_comment(line: str) -> str:
    for marker in ("#", "//"):
        if marker in line:
            line = line.split(marker, 1)[0]
    return line.strip()


def audit_config(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    lines = text.splitlines()

    for lineno, raw in enumerate(lines, 1):
        clean = strip_comment(raw)
        if not clean:
            continue

        # BAO-001: Vulnerable OpenBao version (< 2.6.2, CVE-2026-104088)
        m_img = re.search(r"(?:image:\s*|openbao_version\s*=\s*)['\"]?([^'\"\s]+)['\"]?", clean, re.I)
        if m_img and ("openbao" in clean.lower()):
            val = m_img.group(1)
            tag = val.rsplit(":", 1)[1] if ":" in val else val
            sv = parse_semver(tag)
            if tag == "latest" or (sv is not None and sv < (2, 6, 2)):
                findings.append({
                    "rule_id": "BAO-001",
                    "severity": "CRITICAL",
                    "cve": "CVE-2026-104088",
                    "title": "Vulnerable OpenBao version (< 2.6.2)",
                    "detail": f"Detected OpenBao version '{val}'; CVE-2026-104088 inline auth operation bypass fixed in 2.6.2.",
                    "remediation": "Upgrade OpenBao to >= 2.6.2 and pin exact image tag.",
                    "line": lineno,
                })

        # BAO-002: TLS disabled on listener
        if re.search(r"\btls_disable\s*=\s*(?:1|true|\"1\"|\"true\")", clean, re.I):
            findings.append({
                "rule_id": "BAO-002",
                "severity": "CRITICAL",
                "cve": "CVE-2026-104088",
                "title": "Plaintext HTTP listener (tls_disable enabled)",
                "detail": "OpenBao listener disables TLS, exposing tokens and secrets in transit.",
                "remediation": "Set tls_disable = false and configure tls_cert_file / tls_key_file.",
                "line": lineno,
            })

        # BAO-003: raw_storage_endpoint enabled
        if re.search(r"\braw_storage_endpoint\s*=\s*true", clean, re.I):
            findings.append({
                "rule_id": "BAO-003",
                "severity": "HIGH",
                "cve": "CVE-2026-104088",
                "title": "raw_storage_endpoint enabled",
                "detail": "raw_storage_endpoint allows direct reads/writes to underlying barrier storage.",
                "remediation": "Set raw_storage_endpoint = false in production.",
                "line": lineno,
            })

        # BAO-004: disable_mlock = true (memory swap leakage)
        if re.search(r"\bdisable_mlock\s*=\s*true", clean, re.I):
            findings.append({
                "rule_id": "BAO-004",
                "severity": "MEDIUM",
                "cve": "CVE-2026-104088",
                "title": "Memory locking disabled (disable_mlock = true)",
                "detail": "Unsealed secrets may be paged out to disk swap.",
                "remediation": "Set disable_mlock = false and grant IPC_LOCK capability.",
                "line": lineno,
            })

        # BAO-005: Dev mode / hardcoded root token
        if re.search(r"(?:BAO_DEV_ROOT_TOKEN_ID|server\s+-dev\b)", clean):
            findings.append({
                "rule_id": "BAO-005",
                "severity": "CRITICAL",
                "cve": "CVE-2026-104088",
                "title": "OpenBao dev mode or static root token configured",
                "detail": f"Line '{clean}' runs OpenBao in insecure dev mode or sets a static root token.",
                "remediation": "Remove -dev / BAO_DEV_ROOT_TOKEN_ID and initialize with Shamir/Auto-Unseal.",
                "line": lineno,
            })

    return findings


def build_sarif(tool_name: str, tool_version: str, info_uri: str, findings: list, target: str) -> dict:
    rules = []
    seen = set()
    results = []
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    for f in findings:
        rid = f["rule_id"]
        if rid not in seen:
            seen.add(rid)
            rules.append({
                "id": rid,
                "name": rid,
                "shortDescription": {"text": f["title"]},
                "help": {"text": f["remediation"]},
                "properties": {"severity": f["severity"], "cve": f.get("cve", "")},
            })
        results.append({
            "ruleId": rid,
            "level": sev_map.get(f["severity"], "warning"),
            "message": {"text": f["detail"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": target},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {
                "driver": {
                    "name": tool_name,
                    "version": tool_version,
                    "informationUri": info_uri,
                    "rules": rules,
                }
            },
            "results": results,
        }],
    }


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit OpenBao config for CVE-2026-104088 & hardening.")
    ap.add_argument("target")
    ap.add_argument("--sarif", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    with open(args.target, encoding="utf-8") as f:
        text = f.read()
    findings = audit_config(text)
    if args.sarif:
        print(json.dumps(build_sarif(TOOL_NAME, TOOL_VERSION, INFO_URI, findings, args.target), indent=2))
    elif args.json:
        print(json.dumps({"tool": TOOL_NAME, "target": args.target, "findings": findings}, indent=2))
    else:
        for item in findings:
            print(f"[{item['severity']}] {item['rule_id']} (L{item['line']}): {item['title']}")
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
