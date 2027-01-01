"""Apache APISIX Gateway & Ingress Hardening Auditor (CVE-2026-156463 / CVE-2026-124719)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any, Dict, List, Tuple

TOOL_NAME = "apisix-auditor"
TOOL_VERSION = "1.0.0"
INFO_URI = "https://www.cve.org/CVERecord?id=CVE-2026-156463"

DEFAULT_ADMIN_KEYS = {
    "edd1c9f034335f136f87ad84b625c8f1",
    "4054f7cf07e344346cd3f287985e76a2",
}


def parse_semver(tag: str) -> Tuple[int, int, int] | None:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", tag)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def audit_config(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    lines = text.splitlines()

    for lineno, raw in enumerate(lines, 1):
        clean = raw.split("#", 1)[0].strip()
        if not clean:
            continue

        # APX-001: Vulnerable APISIX Ingress Controller (2.0.0..2.2.0, CVE-2026-156463)
        m_img = re.search(r"image:\s*['\"]?([^'\"\s]+)['\"]?", clean)
        if m_img:
            img = m_img.group(1)
            low = img.lower()
            tag = img.rsplit(":", 1)[1] if ":" in img else "latest"
            sv = parse_semver(tag)
            if "apisix-ingress-controller" in low:
                if tag == "latest" or (sv is not None and (2, 0, 0) <= sv <= (2, 2, 0)):
                    findings.append({
                        "rule_id": "APX-001",
                        "severity": "CRITICAL",
                        "cve": "CVE-2026-156463",
                        "title": "Vulnerable APISIX Ingress Controller (2.0.0-2.2.0)",
                        "detail": f"Image '{img}' allows secret/Admin API key disclosure via Ingress/Gateway API resources.",
                        "remediation": "Upgrade apisix-ingress-controller beyond 2.2.0 and restrict namespace RBAC.",
                        "line": lineno,
                    })
            elif "apache/apisix" in low:
                if tag == "latest" or (sv is not None and sv < (3, 20, 0)):
                    findings.append({
                        "rule_id": "APX-002",
                        "severity": "HIGH",
                        "cve": "CVE-2026-124719",
                        "title": "Outdated Apache APISIX gateway image (< 3.20.0)",
                        "detail": f"Image '{img}' is older than 3.20.0 (CVE-2026-124719).",
                        "remediation": "Upgrade apache/apisix to >= 3.20.0.",
                        "line": lineno,
                    })

        # APX-003: Hardcoded default Admin API key
        m_key = re.search(r"\bkey:\s*['\"]?([a-zA-Z0-9_-]+)['\"]?", clean)
        if m_key and (m_key.group(1).lower() in DEFAULT_ADMIN_KEYS or len(m_key.group(1)) < 24):
            findings.append({
                "rule_id": "APX-003",
                "severity": "CRITICAL",
                "cve": "CVE-2026-156463",
                "title": "Default or weak APISIX Admin API key",
                "detail": f"Admin key '{m_key.group(1)[:12]}...' matches upstream default or is < 24 chars.",
                "remediation": "Rotate admin_key to a >= 32-char random secret stored outside plaintext git.",
                "line": lineno,
            })

        # APX-004: allow_admin: 0.0.0.0/0
        if re.search(r"0\.0\.0\.0/0|::/0", clean):
            findings.append({
                "rule_id": "APX-004",
                "severity": "HIGH",
                "cve": "CVE-2026-156463",
                "title": "Admin API allowlist open to 0.0.0.0/0 or ::/0",
                "detail": "allow_admin permits connections from any IP address.",
                "remediation": "Restrict allow_admin to 127.0.0.0/24 or internal management CIDR.",
                "line": lineno,
            })

        # APX-005: Plaintext etcd endpoint
        if re.search(r"http://[^\s'\"]+:2379", clean):
            findings.append({
                "rule_id": "APX-005",
                "severity": "MEDIUM",
                "cve": "CVE-2026-156463",
                "title": "Plaintext HTTP etcd endpoint configured",
                "detail": f"etcd host '{clean}' lacks TLS encryption.",
                "remediation": "Use https:// etcd endpoints with client certificate mTLS.",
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
    ap = argparse.ArgumentParser(description="Audit Apache APISIX config for CVE-2026-156463 & hardening.")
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
