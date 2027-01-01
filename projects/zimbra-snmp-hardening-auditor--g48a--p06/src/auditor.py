#!/usr/bin/env python3
"""Offline Zimbra Collaboration (ZCS) localconfig.xml hardening auditor targeting CVE-2026-73570 (CISA KEV)."""
import argparse, json, re, sys
import xml.etree.ElementTree as ET
from pathlib import Path

def to_sarif(tool_name: str, target: str, findings: list[dict]) -> dict:
    rules = {}
    results = []
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "name": f["title"],
                "shortDescription": {"text": f["title"]},
                "help": {"text": f["remediation"]},
                "properties": {"cve": f.get("cve", "")},
            }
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
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0", "rules": list(rules.values())}},
            "results": results,
        }],
    }


def _ver_tuple(v: str):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", v)
    return tuple(int(x) for x in m.groups()) if m else None


def audit_config(xml_text: str) -> list[dict]:
    if re.search(r"<!\s*(DOCTYPE|ENTITY)\b", xml_text, re.IGNORECASE):
        raise ValueError("Refusing XML with DOCTYPE/ENTITY declarations (XXE protection)")
    root = ET.fromstring(xml_text)
    if root.tag.lower() != "localconfig":
        raise ValueError(f"Expected <localconfig> root element, got <{root.tag}>")
    kv = {}
    for key_el in root.findall("key"):
        name = key_el.attrib.get("name", "").strip()
        val_el = key_el.find("value")
        val = (val_el.text or "").strip() if val_el is not None else ""
        kv[name] = val

    findings = []
    ver = kv.get("zimbra_version", "")
    vt = _ver_tuple(ver)
    snmp_on = kv.get("snmp_notify", "").lower() in ("true", "1", "yes")
    if vt and vt < (10, 1, 20) and snmp_on:
        findings.append({
            "rule_id": "ZCS-001", "severity": "CRITICAL", "cve": "CVE-2026-73570",
            "title": "Zimbra < 10.1.20 with snmp_notify enabled (unauthenticated OS command injection)",
            "detail": f"zimbra_version={ver} with snmp_notify=true is actively exploited under CVE-2026-73570.",
            "remediation": "Upgrade to Zimbra 10.1.20+ immediately and disable zimbra-snmp if unused.",
            "line": 1,
        })
    elif snmp_on:
        findings.append({
            "rule_id": "ZCS-002", "severity": "MEDIUM", "cve": "CVE-2026-73570",
            "title": "SNMP trap notification enabled on Zimbra node",
            "detail": "snmp_notify is active; verify zimbra-snmp patch level >= 10.1.20.",
            "remediation": "Disable snmp_notify unless required and restrict trap destinations.",
            "line": 1,
        })

    trap_host = kv.get("snmp_trap_host", "")
    if trap_host and not re.match(r"^(127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|localhost$)", trap_host):
        findings.append({
            "rule_id": "ZCS-003", "severity": "HIGH", "cve": "CWE-200",
            "title": "External or non-RFC1918 snmp_trap_host configured",
            "detail": f"snmp_trap_host={trap_host} sends SNMP alerts outside private networks.",
            "remediation": "Point snmp_trap_host strictly to an internal monitoring collector.",
            "line": 1,
        })

    mail_mode = kv.get("zimbraMailMode", "").lower()
    if mail_mode in ("http", "mixed", "both"):
        findings.append({
            "rule_id": "ZCS-004", "severity": "HIGH", "cve": "CWE-319",
            "title": "Plaintext HTTP mail mode enabled",
            "detail": f"zimbraMailMode={mail_mode} permits unencrypted webmail sessions.",
            "remediation": "Set zimbraMailMode=https (or redirect) via zmtlsctl.",
            "line": 1,
        })

    ldap_pw = kv.get("zimbra_ldap_password", "")
    if ldap_pw and (len(ldap_pw) < 14 or ldap_pw.lower() in ("zimbra", "password", "changeme", "admin123")):
        findings.append({
            "rule_id": "ZCS-005", "severity": "HIGH", "cve": "CWE-521",
            "title": "Weak or default zimbra_ldap_password detected",
            "detail": "LDAP service password is weak or shorter than 14 characters.",
            "remediation": "Rotate zimbra_ldap_password with a high-entropy 24+ char secret.",
            "line": 1,
        })
    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Zimbra localconfig.xml Offline Hardening Auditor (CVE-2026-73570)")
    ap.add_argument("config_file", help="Path to localconfig.xml")
    grp = ap.add_mutually_exclusive_group()
    grp.add_argument("--json", action="store_true")
    grp.add_argument("--sarif", action="store_true")
    args = ap.parse_args(argv)
    try:
        text = Path(args.config_file).read_text(encoding="utf-8")
        findings = audit_config(text)
    except (OSError, UnicodeDecodeError, ET.ParseError, ValueError) as exc:
        print(f"Error auditing '{args.config_file}': {exc}", file=sys.stderr)
        return 1
    if args.sarif:
        print(json.dumps(to_sarif("zimbra-snmp-auditor", args.config_file, findings), indent=2))
    elif args.json:
        print(json.dumps({"tool": "zimbra-snmp-auditor", "target": args.config_file, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']}: {f['title']}")
    return 2 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
