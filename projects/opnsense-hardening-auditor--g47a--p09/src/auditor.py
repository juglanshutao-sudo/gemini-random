"""OPNsense Firewall config.xml Hardening Auditor (CVE-2026-58391 / CVE-2026-119423)."""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Tuple

TOOL_NAME = "opnsense-auditor"
TOOL_VERSION = "1.0.0"
INFO_URI = "https://www.cve.org/CVERecord?id=CVE-2026-119423"

XSS_META_RE = re.compile(r'["\'<>]|on(?:load|error|mouseover|click|focus)\s*=|javascript:', re.I)


def parse_ver(v: str) -> Tuple[int, int, int] | None:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", v)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def _find_line(text: str, needle: str) -> int:
    for idx, line in enumerate(text.splitlines(), 1):
        if needle in line:
            return idx
    return 1


def audit_xml(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    root = ET.fromstring(text)

    # OPN-001: Vulnerable OPNsense firmware version (< 26.7.8 covers CVE-2026-58391 & CVE-2026-119423)
    ver_str = (root.findtext("./system/firmware/version") or root.findtext("./version") or "").strip()
    sv = parse_ver(ver_str)
    if sv is not None and sv < (26, 7, 8):
        cve = "CVE-2026-58391, CVE-2026-119423" if sv < (26, 1, 11) else "CVE-2026-119423"
        findings.append({
            "rule_id": "OPN-001",
            "severity": "HIGH",
            "cve": cve,
            "title": f"Outdated OPNsense firmware version ({ver_str} < 26.7.8)",
            "detail": f"Version {ver_str} is exposed to {cve} (stored XSS / core log injection).",
            "remediation": "Upgrade OPNsense core to >= 26.7.8.",
            "line": _find_line(text, ver_str),
        })

    # OPN-002: Stored XSS payload / HTML metacharacters in Alias or Category descriptions (CVE-2026-58391)
    seen_els = set()
    for tag_path in (".//aliases/alias/description", ".//categories/category/name"):
        for el in root.findall(tag_path):
            if id(el) in seen_els:
                continue
            seen_els.add(id(el))
            val = (el.text or "").strip()
            if val and XSS_META_RE.search(val):
                findings.append({
                    "rule_id": "OPN-002",
                    "severity": "HIGH",
                    "cve": "CVE-2026-58391",
                    "title": "Suspicious HTML/XSS metacharacters in firewall alias/category",
                    "detail": f"Field '{tag_path}' contains quote/HTML event pattern: {val[:60]}",
                    "remediation": "Sanitize alias descriptions and category names and upgrade OPNsense >= 26.1.11.",
                    "line": _find_line(text, val[:20]),
                })

    # OPN-003: WebGUI HTTP plaintext
    proto = (root.findtext("./system/webgui/protocol") or "").strip().lower()
    if proto == "http":
        findings.append({
            "rule_id": "OPN-003",
            "severity": "HIGH",
            "cve": "CVE-2026-58391",
            "title": "OPNsense WebGUI served over plaintext HTTP",
            "detail": "<webgui><protocol>http</protocol> lacks transport encryption.",
            "remediation": "Configure <webgui><protocol>https</protocol> and disable HTTP fallback.",
            "line": _find_line(text, "<protocol>"),
        })

    # OPN-004: SSH root login or password auth enabled
    ssh = root.find("./system/ssh")
    if ssh is not None and (ssh.findtext("enabled") or "").strip() == "enabled":
        if (ssh.findtext("permitrootlogin") or "").strip() == "1":
            findings.append({
                "rule_id": "OPN-004",
                "severity": "HIGH",
                "cve": "CVE-2026-119423",
                "title": "SSH root login enabled",
                "detail": "<permitrootlogin>1</permitrootlogin> allows direct root SSH login.",
                "remediation": "Disable permitrootlogin and use non-root sudo/wheel accounts.",
                "line": _find_line(text, "permitrootlogin"),
            })
        if (ssh.findtext("passwordauth") or "").strip() == "1":
            findings.append({
                "rule_id": "OPN-005",
                "severity": "MEDIUM",
                "cve": "CVE-2026-119423",
                "title": "SSH password authentication enabled",
                "detail": "<passwordauth>1</passwordauth> exposes SSH to credential stuffing.",
                "remediation": "Set <passwordauth>0</passwordauth> and enforce SSH key authentication.",
                "line": _find_line(text, "passwordauth"),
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
    ap = argparse.ArgumentParser(description="Audit OPNsense config.xml for CVE-2026-58391 / CVE-2026-119423.")
    ap.add_argument("target")
    ap.add_argument("--sarif", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    with open(args.target, encoding="utf-8") as f:
        text = f.read()
    findings = audit_xml(text)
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
