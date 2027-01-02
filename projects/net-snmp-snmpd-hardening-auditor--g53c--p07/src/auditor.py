"""Offline Static Security Auditor for Net-SNMP snmpd.conf (JSON + SARIF 2.1.0)."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import List

def to_sarif(tool_name: str, file_path: str, findings: list) -> dict:
    rules = []
    seen = set()
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in seen:
            seen.add(rid)
            rules.append({
                "id": rid,
                "name": rid,
                "shortDescription": {"text": f["title"]},
                "defaultConfiguration": {"level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning"},
            })
        results.append({
            "ruleId": rid,
            "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": str(file_path)},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0", "rules": rules}},
            "results": results,
        }],
    }


def _strip_comment(line: str) -> str:
    in_q = None
    out = []
    for ch in line:
        if in_q:
            out.append(ch)
            if ch == in_q:
                in_q = None
        else:
            if ch in ("'", '"'):
                in_q = ch
                out.append(ch)
            elif ch == "#":
                break
            else:
                out.append(ch)
    return "".join(out).strip()


def _is_vuln_510_pre(ver: str) -> bool:
    v = ver.strip().lower()
    # 5.10.pre1 / 5.10.pre2 / 5.10.rc1 (< 5.10.rc2)
    return bool(re.match(r"^5\.10\.(pre\d+|rc1)$", v))


def audit_config(text: str, version: str = "") -> List[dict]:
    findings = []
    if version and _is_vuln_510_pre(version):
        findings.append({
            "rule_id": "SNMP-CVE-2026-151973-151974",
            "severity": "CRITICAL",
            "title": "Net-SNMP 5.10.pre/rc1 VACM drop & nsExtendConfigTable RCE",
            "message": f"Net-SNMP {version} is affected by CVE-2026-151973 / CVE-2026-151974. Upgrade to >= 5.10.rc2.",
            "line": 1,
        })

    has_authpriv = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw)
        if not line:
            continue
        toks = line.split()
        cmd = toks[0].lower()
        if cmd in ("rwcommunity", "rwcommunity6"):
            findings.append({
                "rule_id": "SNMP-RWCOMMUNITY",
                "severity": "CRITICAL",
                "title": "SNMPv1/v2c read-write community enabled (nsExtend RCE vector)",
                "message": "Remove rwcommunity/rwcommunity6 and use SNMPv3 authPriv only.",
                "line": lineno,
            })
        elif cmd in ("rocommunity", "rocommunity6"):
            comm = toks[1].strip("\"'").lower() if len(toks) > 1 else ""
            if comm in ("public", "private", "community") or len(toks) <= 2 or "default" in line.lower():
                findings.append({
                    "rule_id": "SNMP-WEAK-ROCOMMUNITY",
                    "severity": "HIGH",
                    "title": "Default or unrestricted SNMPv1/v2c rocommunity",
                    "message": "Eliminate default 'public'/'private' communities and restrict source subnets.",
                    "line": lineno,
                })
        elif cmd == "agentaddress":
            val = " ".join(toks[1:]).lower()
            if re.search(r"(udp6?:)?(0\.0\.0\.0|\[::\]|\*)?:?161\b", val) and "127.0.0.1" not in val and "localhost" not in val and "10." not in val:
                findings.append({
                    "rule_id": "SNMP-WILDCARD-LISTEN",
                    "severity": "HIGH",
                    "title": "snmpd bound to wildcard interface",
                    "message": "Bind agentAddress to loopback or an isolated management IP.",
                    "line": lineno,
                })
        elif cmd in ("rouser", "rwuser"):
            rest = " ".join(toks[2:]).lower()
            if "noauth" in rest or "authnopriv" in rest:
                findings.append({
                    "rule_id": "SNMP-V3-WEAK-SECLEVEL",
                    "severity": "HIGH",
                    "title": "SNMPv3 user permits unencrypted noauth/authnopriv access",
                    "message": "Enforce 'priv' (authPriv) security level for all SNMPv3 users.",
                    "line": lineno,
                })
            elif "priv" in rest:
                has_authpriv = True
        elif cmd == "createuser":
            low = line.lower()
            if re.search(r"\b(md5|des)\b", low):
                findings.append({
                    "rule_id": "SNMP-V3-WEAK-CRYPTO",
                    "severity": "HIGH",
                    "title": "SNMPv3 user configured with legacy MD5 or DES",
                    "message": "Use SHA-256/SHA-512 authentication and AES-128/AES-256 privacy.",
                    "line": lineno,
                })
        elif cmd in ("extend", "extend-sh", "exec"):
            findings.append({
                "rule_id": "SNMP-EXTEND-ENABLED",
                "severity": "MEDIUM",
                "title": "NET-SNMP-EXTEND-MIB command execution directive active",
                "message": "Remove unnecessary extend/exec directives to minimize CVE-2026-151974 impact.",
                "line": lineno,
            })

    if not has_authpriv:
        findings.append({
            "rule_id": "SNMP-NO-V3-AUTHPRIV",
            "severity": "MEDIUM",
            "title": "No SNMPv3 authPriv user configured",
            "message": "Provision at least one rouser with 'priv' (authPriv) security level.",
            "line": 1,
        })
    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Net-SNMP snmpd Hardening Auditor")
    ap.add_argument("config", help="Path to snmpd.conf")
    ap.add_argument("--version", default="", help="Deployed Net-SNMP version (e.g. 5.10.pre2)")
    ap.add_argument("--format", choices=("json", "sarif"), default="json")
    args = ap.parse_args(argv)
    text = Path(args.config).read_text(encoding="utf-8")
    findings = audit_config(text, args.version)
    if args.format == "sarif":
        print(json.dumps(to_sarif("net-snmp-snmpd-hardening-auditor", args.config, findings), indent=2))
    else:
        print(json.dumps({"tool": "net-snmp-snmpd-hardening-auditor", "findings": findings}, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
