"""pfSense Firewall config.xml Hardening Auditor (V2, CVE-2026-92182 / ZDI-26-960)."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from typing import Any, Dict, List

TOOL_NAME = "pfsense-auditor"
TOOL_VERSION = "1.1.0"
INFO_URI = "https://pellera.com/blog/pfsense-authentication-bypass-cve-2026-92182-rce/"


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


def _port_matches_mgmt(port_str: str, mgmt_ports: set[int]) -> bool:
    s = port_str.strip()
    if not s:
        return False
    if "-" in s:
        parts = s.split("-", 1)
        if parts[0].isdigit() and parts[1].isdigit():
            lo, hi = int(parts[0]), int(parts[1])
            return any(lo <= mp <= hi for mp in mgmt_ports)
    return s.isdigit() and int(s) in mgmt_ports


def audit_xml(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    root = _safe_parse_xml(text, "pfsense")

    # PFS-001: External LDAP/RADIUS auth active with XMLRPC surface
    authserver = (root.findtext("./system/webgui/authmode") or "").strip()
    ext_servers = [
        (srv.findtext("name") or "").strip()
        for srv in root.findall("./system/authserver")
        if (srv.findtext("type") or "").strip().lower() in ("ldap", "radius")
    ]
    has_ext_auth = bool(ext_servers)
    using_ext_auth = authserver.lower() not in ("", "local database")
    if has_ext_auth and using_ext_auth:
        findings.append({
            "rule_id": "PFS-001",
            "severity": "CRITICAL",
            "cve": "CVE-2026-92182",
            "title": "External LDAP/RADIUS auth active with XMLRPC surface (CVE-2026-92182)",
            "detail": f"authmode='{authserver}' with external LDAP/RADIUS exposes xmlrpc.php auth bypass -> Root RCE.",
            "remediation": "Patch pfSense for CVE-2026-92182, isolate xmlrpc.php to dedicated sync VLAN, and audit LDAP users.",
            "line": _find_line_active(text, "<authserver>"),
        })

    # PFS-002: WebGUI plaintext HTTP
    proto = (root.findtext("./system/webgui/protocol") or "").strip().lower()
    if proto == "http":
        findings.append({
            "rule_id": "PFS-002",
            "severity": "HIGH",
            "cve": "CVE-2026-92182",
            "title": "WebGUI uses plaintext HTTP protocol",
            "detail": "<webgui><protocol>http</protocol> transmits admin credentials in cleartext.",
            "remediation": "Switch <webgui><protocol> to https and enable HTTPS redirect.",
            "line": _find_line_active(text, "<protocol>http</protocol>"),
        })

    # PFS-003: SSH enabled without key-only enforcement ('both' still permits passwords)
    ssh_el = root.find("./system/ssh")
    if ssh_el is not None and ssh_el.find("enable") is not None:
        sshdkeyonly = (ssh_el.findtext("sshdkeyonly") or "").strip().lower()
        if sshdkeyonly != "enabled":
            findings.append({
                "rule_id": "PFS-003",
                "severity": "HIGH",
                "cve": "CVE-2026-92182",
                "title": "SSH enabled with password authentication allowed",
                "detail": f"SSH daemon has sshdkeyonly='{sshdkeyonly or 'unset'}' (must be 'enabled' for key-only).",
                "remediation": "Set <sshdkeyonly>enabled</sshdkeyonly> to enforce public-key SSH authentication.",
                "line": _find_line_active(text, "<ssh>"),
            })

    # PFS-004: DNS rebinding check disabled
    if root.find("./system/webgui/nodnsrebindcheck") is not None:
        findings.append({
            "rule_id": "PFS-004",
            "severity": "MEDIUM",
            "cve": "CVE-2026-92182",
            "title": "WebGUI DNS Rebinding check disabled",
            "detail": "<nodnsrebindcheck/> weakens protection against browser-based DNS rebinding attacks.",
            "remediation": "Remove <nodnsrebindcheck/> and configure explicit Alternate Hostnames.",
            "line": _find_line_active(text, "nodnsrebindcheck"),
        })

    # PFS-005: Enabled WAN pass rule exposing management ports (including custom webgui port, ranges, or <any/>)
    mgmt_ports = {80, 443, 22}
    custom_gui = (root.findtext("./system/webgui/port") or "").strip()
    if custom_gui.isdigit():
        mgmt_ports.add(int(custom_gui))

    for rule in root.findall("./filter/rule"):
        if rule.find("disabled") is not None:
            continue
        iface = (rule.findtext("interface") or "").strip().lower()
        rtype = (rule.findtext("type") or "").strip().lower()
        if iface != "wan" or rtype != "pass":
            continue
        dst = rule.find("./destination")
        if dst is None:
            continue
        dst_port = (dst.findtext("port") or "").strip()
        is_any = dst.find("any") is not None and not dst_port
        if is_any or _port_matches_mgmt(dst_port, mgmt_ports):
            findings.append({
                "rule_id": "PFS-005",
                "severity": "CRITICAL",
                "cve": "CVE-2026-92182",
                "title": f"WAN pass rule exposes management surface ({dst_port or 'any'})",
                "detail": f"Active WAN pass rule allows external access to port '{dst_port or 'any'}'.",
                "remediation": "Remove WAN pass rules exposing WebGUI/SSH/xmlrpc and require VPN access.",
                "line": _find_line_active(text, f"<port>{dst_port}</port>" if dst_port else "<any/>"),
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
                   "Audit pfSense config.xml for CVE-2026-92182 & hardening.", argv)


if __name__ == "__main__":
    sys.exit(main())
