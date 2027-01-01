#!/usr/bin/env python3
"""Offline PAN-OS running-config.xml auditor (V2): missing <service>/<permitted-ip> defaults, prerelease, findall."""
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
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(rules.values())}},
            "results": results,
        }],
    }


def _ver_key(v: str):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)(?:-([A-Za-z0-9.]+))?", v)
    if not m:
        return None
    pre = m.group(4)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), 0 if pre else 1, pre or "")


def audit_config(xml_text: str) -> list[dict]:
    no_comments = re.sub(r"<!--.*?-->", "", xml_text, flags=re.DOTALL)
    if re.search(r"<!\s*(DOCTYPE|ENTITY)\b", no_comments, re.IGNORECASE):
        raise ValueError("Refusing XML with DOCTYPE/ENTITY declarations (XXE protection)")
    root = ET.fromstring(xml_text)
    if root.tag.split("}", 1)[-1].lower() != "config":
        raise ValueError(f"Expected <config> root element, got <{root.tag}>")
    findings = []

    ver = root.attrib.get("version", "") or (root.findtext(".//sw-version") or "")
    vk = _ver_key(ver)
    if vk and vk < (12, 2, 3, 1, ""):
        findings.append({
            "rule_id": "PAN-001", "severity": "CRITICAL", "cve": "CVE-2026-0310",
            "title": "PAN-OS < 12.2.3 vulnerable to XML buffer overflow Root RCE (CVE-2026-0310)",
            "detail": f"Detected PAN-OS version {ver} (< 12.2.3).",
            "remediation": "Upgrade to PAN-OS 12.2.3+ (or 12.2.4+ for CVE-2026-0343 ATP coverage).",
            "line": 1,
        })

    systems = root.findall(".//deviceconfig/system")
    for sys_el in systems:
        entries = sys_el.findall("permitted-ip/entry")
        if not entries:
            findings.append({
                "rule_id": "PAN-002", "severity": "CRITICAL", "cve": "CVE-2026-0310",
                "title": "Management interface missing permitted-ip allowlist (defaults to any)",
                "detail": "No <permitted-ip> entries configured under deviceconfig/system.",
                "remediation": "Restrict permitted-ip strictly to a dedicated jump-box subnet.",
                "line": 1,
            })
        else:
            for entry in entries:
                ip = entry.attrib.get("name", "").strip().lower()
                if ip in ("0.0.0.0/0", "::/0", "any"):
                    findings.append({
                        "rule_id": "PAN-002", "severity": "CRITICAL", "cve": "CVE-2026-0310",
                        "title": "Unrestricted management interface permitted-ip (0.0.0.0/0)",
                        "detail": f"Management interface permits {ip}, exposing XML/API surfaces to unauthenticated RCE.",
                        "remediation": "Restrict permitted-ip strictly to a dedicated jump-box subnet.",
                        "line": 1,
                    })

        svc = sys_el.find("service")
        dis_http = (svc.findtext("disable-http") if svc is not None else None) or "no"
        dis_tel = (svc.findtext("disable-telnet") if svc is not None else None) or "no"
        if dis_http.strip().lower() != "yes":
            findings.append({
                "rule_id": "PAN-003", "severity": "HIGH", "cve": "CWE-319",
                "title": "Plaintext HTTP management service not disabled",
                "detail": "deviceconfig/system/service/disable-http is absent or not set to yes.",
                "remediation": "Set `<disable-http>yes</disable-http>`.",
                "line": 1,
            })
        if dis_tel.strip().lower() != "yes":
            findings.append({
                "rule_id": "PAN-004", "severity": "HIGH", "cve": "CWE-319",
                "title": "Plaintext Telnet management service not disabled",
                "detail": "deviceconfig/system/service/disable-telnet is absent or not set to yes.",
                "remediation": "Set `<disable-telnet>yes</disable-telnet>`.",
                "line": 1,
            })

    for snmp_v2 in root.findall(".//deviceconfig/system/snmp-setting/access-setting/version/v2c"):
        comm = (snmp_v2.findtext("snmp-community-string") or "").strip().lower()
        if comm in ("public", "private", ""):
            findings.append({
                "rule_id": "PAN-005", "severity": "MEDIUM", "cve": "CWE-798",
                "title": "SNMPv2c enabled with default/empty community string",
                "detail": "SNMPv2c uses weak community credentials.",
                "remediation": "Migrate to SNMPv3 with SHA-256 authentication and AES encryption.",
                "line": 1,
            })
    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="PAN-OS running-config.xml Offline Hardening Auditor (CVE-2026-0310)")
    ap.add_argument("config_file", help="Path to PAN-OS running-config.xml")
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
        print(json.dumps(to_sarif("panos-firewall-auditor", args.config_file, findings), indent=2))
    elif args.json:
        print(json.dumps({"tool": "panos-firewall-auditor", "target": args.config_file, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']}: {f['title']}")
    return 2 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
