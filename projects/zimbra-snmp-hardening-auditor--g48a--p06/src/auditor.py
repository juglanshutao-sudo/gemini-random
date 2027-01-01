#!/usr/bin/env python3
"""Offline Zimbra localconfig.xml auditor (V2): ipaddress validation, prerelease semver, duplicate keys, namespaces."""
import argparse, ipaddress, json, re, sys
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


def _is_private_host(host: str) -> bool:
    h = host.strip().lower()
    if h == "localhost":
        return True
    try:
        ip = ipaddress.ip_address(h.strip("[]"))
        return ip.is_loopback or any(ip in ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7"))
    except ValueError:
        return False


def audit_config(xml_text: str) -> list[dict]:
    no_comments = re.sub(r"<!--.*?-->", "", xml_text, flags=re.DOTALL)
    if re.search(r"<!\s*(DOCTYPE|ENTITY)\b", no_comments, re.IGNORECASE):
        raise ValueError("Refusing XML with DOCTYPE/ENTITY declarations (XXE protection)")
    root = ET.fromstring(xml_text)
    if root.tag.split("}", 1)[-1].lower() != "localconfig":
        raise ValueError(f"Expected <localconfig> root element, got <{root.tag}>")

    kv: dict[str, list[str]] = {}
    for el in root:
        if el.tag.split("}", 1)[-1].lower() != "key":
            continue
        name = el.attrib.get("name", "").strip()
        val = ""
        for ch in el:
            if ch.tag.split("}", 1)[-1].lower() == "value":
                val = (ch.text or "").strip()
                break
        kv.setdefault(name, []).append(val)

    findings = []
    vers = kv.get("zimbra_version", [])
    vuln_ver = any((vk := _ver_key(v)) is not None and vk < (10, 1, 20, 1, "") for v in vers)
    snmp_on = any(v.lower() in ("true", "1", "yes") for v in kv.get("snmp_notify", []))
    if vuln_ver and snmp_on:
        findings.append({
            "rule_id": "ZCS-001", "severity": "CRITICAL", "cve": "CVE-2026-73570",
            "title": "Zimbra < 10.1.20 with snmp_notify enabled (unauthenticated OS command injection)",
            "detail": f"zimbra_version={vers} with snmp_notify=true is actively exploited under CVE-2026-73570.",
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

    for trap_host in kv.get("snmp_trap_host", []):
        if trap_host and not _is_private_host(trap_host):
            findings.append({
                "rule_id": "ZCS-003", "severity": "HIGH", "cve": "CWE-200",
                "title": "External or non-private snmp_trap_host configured",
                "detail": f"snmp_trap_host={trap_host} is not a private/loopback IP or localhost.",
                "remediation": "Point snmp_trap_host strictly to an internal monitoring collector IP.",
                "line": 1,
            })

    for mail_mode in kv.get("zimbraMailMode", []):
        if mail_mode.lower() in ("http", "mixed", "both"):
            findings.append({
                "rule_id": "ZCS-004", "severity": "HIGH", "cve": "CWE-319",
                "title": "Plaintext HTTP mail mode enabled",
                "detail": f"zimbraMailMode={mail_mode} permits unencrypted webmail sessions.",
                "remediation": "Set zimbraMailMode=https (or redirect) via zmtlsctl.",
                "line": 1,
            })

    for ldap_pw in kv.get("zimbra_ldap_password", []):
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
