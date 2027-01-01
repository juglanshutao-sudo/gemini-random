#!/usr/bin/env python3
"""Offline Cisco ASA / FTD running-config auditor (V2): indented webvpn scoping, full headers, IPv6/0-0 rules."""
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
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(rules.values())}},
            "results": results,
        }],
    }


def _parse_ver(s: str):
    m = re.search(r"(\d+)\.(\d+)(?:\((\d+)\)(\d+)?|\.(\d+)(?:\.(\d+))?)?", s)
    if not m:
        return None
    maj, mn = int(m.group(1)), int(m.group(2))
    patch = int(m.group(3) or m.group(5) or 0)
    interim = int(m.group(4) or m.group(6) or 0)
    return (maj, mn, patch, interim)


def audit_config(text: str) -> list[dict]:
    findings = []
    asa_ver = None
    ftd_ver = None
    ver_line = 1
    ver_str = ""
    in_webvpn = False
    webvpn_ifaces: dict[str, int] = {}
    ikev2_ifaces: list[tuple[int, str]] = []

    for idx, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("!"):
            if stripped.startswith("!"):
                in_webvpn = False
            continue
        indented = len(raw) > len(raw.lstrip(" \t"))
        low = stripped.lower()

        if not indented:
            if re.match(r"^webvpn\s*$", low):
                in_webvpn = True
                continue
            else:
                in_webvpn = False

        if in_webvpn and indented:
            m_no = re.match(r"^no\s+enable\s+(\S+)", low)
            m_en = re.match(r"^enable\s+(\S+)", low)
            if m_no:
                webvpn_ifaces.pop(m_no.group(1), None)
            elif m_en:
                webvpn_ifaces[m_en.group(1)] = idx
            continue

        m_asa = re.match(r"^(?:cisco\s+adaptive\s+security\s+appliance\s+software|asa)\s+version\s+([\d.()]+)", low)
        m_ftd = re.match(r"^(?:cisco\s+)?(?:firepower\s+threat\s+defense|ftd)\s+version\s+([\d.()]+)", low)
        if m_asa:
            ver_str = m_asa.group(1)
            asa_ver = _parse_ver(ver_str)
            ver_line = idx
        elif m_ftd:
            ver_str = m_ftd.group(1)
            ftd_ver = _parse_ver(ver_str)
            ver_line = idx

        if re.search(r"^crypto\s+ikev2\s+enable\s+\S+.*client-services", low):
            ikev2_ifaces.append((idx, stripped))

        if re.match(r"^telnet\s+(?:0(?:\.0\.0\.0)?\s+0(?:\.0\.0\.0)?|::/0)\b", low):
            findings.append({
                "rule_id": "ASA-003", "severity": "HIGH", "cve": "CWE-319",
                "title": "Unrestricted plaintext Telnet management enabled",
                "detail": f"Line {idx} exposes Telnet management to any source.",
                "remediation": "Remove telnet rules and restrict SSH management to dedicated jump hosts.",
                "line": idx,
            })
        if re.match(r"^http\s+(?:0(?:\.0\.0\.0)?\s+0(?:\.0\.0\.0)?|::/0)\b", low):
            findings.append({
                "rule_id": "ASA-004", "severity": "HIGH", "cve": "CWE-284",
                "title": "Unrestricted ASDM HTTPS management access (0.0.0.0/0 or ::/0)",
                "detail": f"Line {idx} allows ASDM management from any address.",
                "remediation": "Restrict `http <subnet> <mask> <mgmt-iface>` to internal admin subnets only.",
                "line": idx,
            })
        if re.match(r"^snmp-server\s+(?:host\s+.*\s+)?community\s+(public|private)\b", low):
            findings.append({
                "rule_id": "ASA-005", "severity": "MEDIUM", "cve": "CWE-798",
                "title": "Default SNMPv1/v2c community string configured",
                "detail": f"Line {idx} uses default SNMP community string.",
                "remediation": "Migrate to SNMPv3 with authPriv (SHA-256 + AES-128).",
                "line": idx,
            })

    vuln_asa = asa_ver is not None and asa_ver < (9, 20, 4, 0)
    vuln_ftd = ftd_ver is not None and ftd_ver < (10, 0, 2, 0)
    has_vpn = bool(webvpn_ifaces) or bool(ikev2_ifaces)
    if (vuln_asa or vuln_ftd) and has_vpn:
        findings.append({
            "rule_id": "ASA-001", "severity": "CRITICAL", "cve": "CVE-2026-131524",
            "title": "Cisco ASA/FTD vulnerable to CVE-2026-131524 unauthenticated VPN RCE",
            "detail": f"Version {ver_str} with active SSL VPN / IKEv2 client-services is exposed to CVE-2026-131524.",
            "remediation": "Upgrade immediately to fixed release (ASA >= 9.20(4) / FTD >= 10.0.2).",
            "line": ver_line,
        })
    elif has_vpn:
        line_no = next(iter(webvpn_ifaces.values())) if webvpn_ifaces else ikev2_ifaces[0][0]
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
    grp.add_argument("--json", action="store_true")
    grp.add_argument("--sarif", action="store_true")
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
