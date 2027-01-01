#!/usr/bin/env python3
"""Offline Cisco ASA / FTD running-config hardening auditor targeting CVE-2026-131524 (CISA KEV)."""
import argparse, json, re, sys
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


def _parse_ver(s: str):
    m = re.search(r"(\d+)\.(\d+)(?:\((\d+)\)|\.(\d+))?", s)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or m.group(4) or 0))


def audit_config(text: str) -> list[dict]:
    findings = []
    lines = text.splitlines()
    vuln_ver = False
    ver_line = 1
    ver_str = ""
    webvpn_ifaces = []
    ikev2_ifaces = []

    for idx, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("!"):
            continue
        low = line.lower()

        m_asa = re.match(r"^asa\s+version\s+([\d.()]+)", low)
        m_ftd = re.match(r"^ftd\s+version\s+([\d.()]+)", low)
        if m_asa:
            ver_str = m_asa.group(1)
            v = _parse_ver(ver_str)
            if v and v < (9, 20, 4):
                vuln_ver = True
                ver_line = idx
        elif m_ftd:
            ver_str = m_ftd.group(1)
            v = _parse_ver(ver_str)
            if v and v < (10, 0, 2):
                vuln_ver = True
                ver_line = idx

        if re.match(r"^enable\s+\S+", low) and not low.startswith("enable password"):
            pass
        if re.match(r"^webvpn\b", low):
            webvpn_ifaces.append((idx, line))
        if re.match(r"^enable\s+(outside|wan|untrust|internet)\b", low):
            webvpn_ifaces.append((idx, line))
        if re.search(r"^crypto\s+ikev2\s+enable\s+\S+.*client-services", low):
            ikev2_ifaces.append((idx, line))

        if re.match(r"^telnet\s+0\.0\.0\.0\s+0\.0\.0\.0\b", low):
            findings.append({
                "rule_id": "ASA-003", "severity": "HIGH", "cve": "CWE-319",
                "title": "Unrestricted plaintext Telnet management enabled",
                "detail": f"Line {idx} exposes Telnet management to 0.0.0.0/0.",
                "remediation": "Remove telnet rules and restrict SSH management to dedicated jump hosts.",
                "line": idx,
            })
        if re.match(r"^http\s+0\.0\.0\.0\s+0\.0\.0\.0\b", low):
            findings.append({
                "rule_id": "ASA-004", "severity": "HIGH", "cve": "CWE-284",
                "title": "Unrestricted ASDM HTTPS management access (0.0.0.0/0)",
                "detail": f"Line {idx} allows ASDM management from any IPv4 address.",
                "remediation": "Restrict `http <subnet> <mask> <mgmt-iface>` to internal admin subnets only.",
                "line": idx,
            })
        if re.match(r"^snmp-server\s+community\s+(public|private)\b", low):
            findings.append({
                "rule_id": "ASA-005", "severity": "MEDIUM", "cve": "CWE-798",
                "title": "Default SNMPv1/v2c community string configured",
                "detail": f"Line {idx} uses default SNMP community string.",
                "remediation": "Migrate to SNMPv3 with authPriv (SHA-256 + AES-128).",
                "line": idx,
            })

    if vuln_ver and (webvpn_ifaces or ikev2_ifaces):
        findings.append({
            "rule_id": "ASA-001", "severity": "CRITICAL", "cve": "CVE-2026-131524",
            "title": "Cisco ASA/FTD vulnerable to CVE-2026-131524 unauthenticated VPN RCE",
            "detail": f"Version {ver_str} with active SSL VPN / IKEv2 client-services is exposed to CVE-2026-131524.",
            "remediation": "Upgrade immediately to fixed September/December 2026 release (ASA >= 9.20(4) / FTD >= 10.0.2).",
            "line": ver_line,
        })
    elif webvpn_ifaces or ikev2_ifaces:
        line_no = (webvpn_ifaces or ikev2_ifaces)[0][0]
        findings.append({
            "rule_id": "ASA-002", "severity": "MEDIUM", "cve": "CVE-2026-131524",
            "title": "Exposed SSL VPN / IKEv2 client-services listener detected",
            "detail": "External VPN web/IKEv2 client-services are enabled; verify patch status against CVE-2026-131524.",
            "remediation": "Disable unused webvpn/IKEv2 client-services and verify fixed firmware build.",
            "line": line_no,
        })
    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Cisco ASA/FTD Offline Hardening Auditor (CVE-2026-131524)")
    ap.add_argument("config_file", help="Path to ASA/FTD running-config")
    grp = ap.add_mutually_exclusive_group()
    grp.add_argument("--json", action="store_true", help="Output JSON")
    grp.add_argument("--sarif", action="store_true", help="Output SARIF 2.1.0")
    args = ap.parse_args(argv)
    try:
        text = Path(args.config_file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading '{args.config_file}': {exc}", file=sys.stderr)
        return 1
    findings = audit_config(text)
    if args.sarif:
        print(json.dumps(to_sarif("cisco-asa-ftd-auditor", args.config_file, findings), indent=2))
    elif args.json:
        print(json.dumps({"tool": "cisco-asa-ftd-auditor", "target": args.config_file, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (L{f['line']}): {f['title']}")
    return 2 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
