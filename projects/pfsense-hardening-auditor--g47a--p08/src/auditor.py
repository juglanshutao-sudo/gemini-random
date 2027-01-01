"""pfSense Firewall config.xml Hardening Auditor (CVE-2026-92182 / ZDI-26-960)."""
from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from typing import Any, Dict, List

TOOL_NAME = "pfsense-auditor"
TOOL_VERSION = "1.0.0"
INFO_URI = "https://pellera.com/blog/pfsense-authentication-bypass-cve-2026-92182-rce/"


def _find_line(text: str, needle: str) -> int:
    for idx, line in enumerate(text.splitlines(), 1):
        if needle in line:
            return idx
    return 1


def audit_xml(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    root = ET.fromstring(text)

    # PFS-001: External LDAP/RADIUS auth server configured (CVE-2026-92182 xmlrpc.php bypass risk)
    authserver = (root.findtext("./system/webgui/authmode") or "").strip()
    has_ext_auth = any(
        (srv.findtext("type") or "").strip().lower() in ("ldap", "radius")
        for srv in root.findall("./system/authserver")
    )
    has_hasync = root.find("./hasync") is not None and bool(
        (root.findtext("./hasync/synchronizetoip") or "").strip()
        or (root.findtext("./hasync/pfsyncenabled") or "").strip() == "on"
    )
    if has_ext_auth and (authserver.lower() not in ("", "local database") or has_hasync):
        findings.append({
            "rule_id": "PFS-001",
            "severity": "CRITICAL",
            "cve": "CVE-2026-92182",
            "title": "External LDAP/RADIUS auth active with XMLRPC surface (CVE-2026-92182)",
            "detail": f"authmode='{authserver or 'external'}' with LDAP/RADIUS server exposes xmlrpc.php auth bypass -> Root RCE.",
            "remediation": "Apply Netgate patch for CVE-2026-92182, restrict xmlrpc.php to dedicated sync VLAN, and audit external auth users.",
            "line": _find_line(text, "<authserver>"),
        })

    # PFS-002: WebGUI running over plaintext HTTP
    proto = (root.findtext("./system/webgui/protocol") or "").strip().lower()
    if proto == "http":
        findings.append({
            "rule_id": "PFS-002",
            "severity": "HIGH",
            "cve": "CVE-2026-92182",
            "title": "WebGUI uses plaintext HTTP protocol",
            "detail": "<webgui><protocol>http</protocol> transmits admin credentials in cleartext.",
            "remediation": "Switch <webgui><protocol> to https and enable HTTPS redirect.",
            "line": _find_line(text, "<protocol>"),
        })

    # PFS-003: SSH enabled without key-only mode
    ssh_el = root.find("./system/ssh")
    if ssh_el is not None and ssh_el.find("enable") is not None:
        sshdkeyonly = (ssh_el.findtext("sshdkeyonly") or "").strip().lower()
        if sshdkeyonly not in ("enabled", "both"):
            findings.append({
                "rule_id": "PFS-003",
                "severity": "HIGH",
                "cve": "CVE-2026-92182",
                "title": "SSH enabled with password authentication allowed",
                "detail": "SSH daemon is enabled without <sshdkeyonly>enabled</sshdkeyonly>.",
                "remediation": "Set <sshdkeyonly>enabled</sshdkeyonly> to enforce public-key SSH authentication.",
                "line": _find_line(text, "<ssh>"),
            })

    # PFS-004: DNS rebinding protection disabled
    if root.find("./system/webgui/nodnsrebindcheck") is not None:
        findings.append({
            "rule_id": "PFS-004",
            "severity": "MEDIUM",
            "cve": "CVE-2026-92182",
            "title": "WebGUI DNS Rebinding check disabled",
            "detail": "<nodnsrebindcheck/> weakens protection against browser-based DNS rebinding attacks.",
            "remediation": "Remove <nodnsrebindcheck/> and configure explicit Alternate Hostnames instead.",
            "line": _find_line(text, "nodnsrebindcheck"),
        })

    # PFS-005: Management port exposed on WAN interface
    for rule in root.findall("./filter/rule"):
        iface = (rule.findtext("interface") or "").strip().lower()
        rtype = (rule.findtext("type") or "").strip().lower()
        dst_port = (rule.findtext("./destination/port") or "").strip()
        if iface == "wan" and rtype == "pass" and dst_port in ("80", "443", "22"):
            findings.append({
                "rule_id": "PFS-005",
                "severity": "CRITICAL",
                "cve": "CVE-2026-92182",
                "title": f"WAN pass rule exposes management port {dst_port}",
                "detail": f"Firewall pass rule on WAN allows external access to port {dst_port} (WebGUI/SSH/xmlrpc).",
                "remediation": "Remove WAN pass rules for ports 80/443/22 and require VPN/bastion access.",
                "line": _find_line(text, f"<port>{dst_port}</port>"),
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
    ap = argparse.ArgumentParser(description="Audit pfSense config.xml for CVE-2026-92182 & hardening.")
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
