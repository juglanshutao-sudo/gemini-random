"""OPNsense Firewall config.xml Hardening Auditor (V2, CVE-2026-58391 / CVE-2026-119423)."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Tuple

TOOL_NAME = "opnsense-auditor"
TOOL_VERSION = "1.1.0"
INFO_URI = "https://www.cve.org/CVERecord?id=CVE-2026-119423"

# Tightened XSS signature: HTML tags, javascript: URI, or event-handler attribute injection
XSS_PAYLOAD_RE = re.compile(
    r"<\s*/?\s*[a-z][^>]*>|on(?:load|error|mouseover|click|focus|mouseenter)\s*=|javascript:",
    re.I,
)


def parse_ver(v: str) -> Tuple[int, int, int, int] | None:
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(?:[_-](?:rc|beta|alpha)[0-9]*)?", v, re.I)
    if not m:
        return None
    patch = int(m.group(3)) if m.group(3) is not None else 0
    is_stable = 0 if re.search(r"[_-](?:rc|beta|alpha)", m.group(0), re.I) else 1
    return int(m.group(1)), int(m.group(2)), patch, is_stable


def _safe_parse_xml(text: str, expected_root: str) -> ET.Element:
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", text, re.I):
        raise ValueError("Refusing XML with DTD/ENTITY declarations (XXE protection)")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError(f"Malformed XML: {exc}") from exc
    if root.tag.lower() != expected_root:
        raise ValueError(f"Unexpected root element <{root.tag}>; expected <{expected_root}>")
    return root


def _find_line_active(text: str, needle: str) -> int:
    stripped = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    for idx, line in enumerate(stripped.splitlines(), 1):
        if needle in line:
            return idx
    return 1


def audit_xml(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    root = _safe_parse_xml(text, "opnsense")

    # OPN-001: Outdated OPNsense firmware version (< 26.7.8)
    ver_str = (root.findtext("./system/firmware/version") or root.findtext("./version") or "").strip()
    sv = parse_ver(ver_str)
    if sv is not None and sv < (26, 7, 8, 1):
        cve = "CVE-2026-58391, CVE-2026-119423" if sv < (26, 1, 11, 1) else "CVE-2026-119423"
        findings.append({
            "rule_id": "OPN-001",
            "severity": "HIGH",
            "cve": cve,
            "title": f"Outdated OPNsense firmware version ({ver_str} < 26.7.8)",
            "detail": f"Version {ver_str} is exposed to {cve} (stored XSS / core log injection).",
            "remediation": "Upgrade OPNsense core to stable >= 26.7.8.",
            "line": _find_line_active(text, ver_str),
        })

    # OPN-002: Stored XSS payload in Alias or Category fields (CVE-2026-58391)
    seen_els = set()
    for tag_path in (".//aliases/alias/description", ".//categories/category/name"):
        for el in root.findall(tag_path):
            if id(el) in seen_els:
                continue
            seen_els.add(id(el))
            val = (el.text or "").strip()
            if val and XSS_PAYLOAD_RE.search(val):
                findings.append({
                    "rule_id": "OPN-002",
                    "severity": "HIGH",
                    "cve": "CVE-2026-58391",
                    "title": "Stored XSS payload pattern in firewall alias/category",
                    "detail": f"Field '{tag_path}' contains HTML/event-handler injection: {val[:60]}",
                    "remediation": "Sanitize alias/category text and upgrade OPNsense >= 26.1.11.",
                    "line": _find_line_active(text, el.tag),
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
            "line": _find_line_active(text, "<protocol>http</protocol>"),
        })

    # OPN-004 / OPN-005: SSH root login or password auth (handles both <enabled>enabled</enabled> and <enabled/>)
    ssh = root.find("./system/ssh")
    if ssh is not None:
        en_el = ssh.find("enabled")
        ssh_on = en_el is not None and ((en_el.text or "").strip().lower() in ("", "enabled", "1", "true"))
        if ssh_on:
            if (ssh.findtext("permitrootlogin") or "").strip() == "1":
                findings.append({
                    "rule_id": "OPN-004",
                    "severity": "HIGH",
                    "cve": "CVE-2026-119423",
                    "title": "SSH root login enabled",
                    "detail": "<permitrootlogin>1</permitrootlogin> allows direct root SSH login.",
                    "remediation": "Disable permitrootlogin and use non-root sudo/wheel accounts.",
                    "line": _find_line_active(text, "permitrootlogin"),
                })
            if (ssh.findtext("passwordauth") or "").strip() == "1":
                findings.append({
                    "rule_id": "OPN-005",
                    "severity": "MEDIUM",
                    "cve": "CVE-2026-119423",
                    "title": "SSH password authentication enabled",
                    "detail": "<passwordauth>1</passwordauth> exposes SSH to credential stuffing.",
                    "remediation": "Set <passwordauth>0</passwordauth> and enforce SSH key authentication.",
                    "line": _find_line_active(text, "passwordauth"),
                })

    return findings


def build_sarif(tool_name: str, tool_version: str, info_uri: str, findings: list, target: str) -> dict:
    rules = []
    rule_idx = {}
    results = []
    sev_map = {"CRITICAL": ("error", "9.5"), "HIGH": ("error", "7.8"), "MEDIUM": ("warning", "5.3"), "LOW": ("note", "3.1")}
    norm_uri = target if "://" in target else os.path.basename(target)
    for f in findings:
        rid = f["rule_id"]
        level, sec_score = sev_map.get(f["severity"], ("warning", "5.0"))
        if rid not in rule_idx:
            rule_idx[rid] = len(rules)
            rules.append({
                "id": rid,
                "name": rid,
                "shortDescription": {"text": f["title"]},
                "fullDescription": {"text": f["detail"]},
                "defaultConfiguration": {"level": level},
                "help": {"text": f["remediation"]},
                "properties": {"severity": f["severity"], "security-severity": sec_score, "cve": f.get("cve", "")},
            })
        results.append({
            "ruleId": rid,
            "ruleIndex": rule_idx[rid],
            "level": level,
            "message": {"text": f["detail"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": norm_uri},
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


def run_cli(audit_fn, tool_name: str, tool_version: str, info_uri: str, desc: str, argv=None) -> int:
    ap = argparse.ArgumentParser(description=desc)
    ap.add_argument("target")
    grp = ap.add_mutually_exclusive_group()
    grp.add_argument("--sarif", action="store_true", help="Output SARIF 2.1.0 JSON")
    grp.add_argument("--json", action="store_true", help="Output structured JSON")
    args = ap.parse_args(argv)
    try:
        with open(args.target, encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading '{args.target}': {exc}", file=sys.stderr)
        return 1
    try:
        findings = audit_fn(text)
    except ValueError as exc:
        print(f"Error parsing '{args.target}': {exc}", file=sys.stderr)
        return 1
    if args.sarif:
        print(json.dumps(build_sarif(tool_name, tool_version, info_uri, findings, args.target), indent=2))
    elif args.json:
        print(json.dumps({"tool": tool_name, "target": args.target, "findings": findings}, indent=2))
    else:
        for item in findings:
            print(f"[{item['severity']}] {item['rule_id']} (L{item['line']}): {item['title']} - {item['detail']}")
        print(f"Total findings: {len(findings)}")
    return 2 if findings else 0


def main(argv=None) -> int:
    return run_cli(audit_xml, TOOL_NAME, TOOL_VERSION, INFO_URI,
                   "Audit OPNsense config.xml for CVE-2026-58391 / CVE-2026-119423.", argv)


if __name__ == "__main__":
    sys.exit(main())
