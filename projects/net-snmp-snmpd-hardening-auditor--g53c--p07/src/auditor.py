"""Offline Static Security Auditor for Net-SNMP snmpd.conf (JSON + SARIF 2.1.0)."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import List

def _sarif_level(sev: str) -> str:
    if sev in ("CRITICAL", "HIGH"):
        return "error"
    if sev == "MEDIUM":
        return "warning"
    return "note"


def to_sarif(tool_name: str, file_path: str, findings: list) -> dict:
    rules = []
    rule_idx = {}
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in rule_idx:
            rule_idx[rid] = len(rules)
            rules.append({
                "id": rid,
                "name": rid,
                "shortDescription": {"text": f["title"]},
                "defaultConfiguration": {"level": _sarif_level(f["severity"])},
            })
        results.append({
            "ruleId": rid,
            "ruleIndex": rule_idx[rid],
            "level": _sarif_level(f["severity"]),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": str(file_path).replace("\\", "/")},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.1.0", "rules": rules}},
            "results": results,
        }],
    }


def _strip_comment(line: str) -> str:
    s = line.lstrip()
    if s.startswith("#"):
        return ""
    in_q = None
    out = []
    for i, ch in enumerate(line):
        if in_q:
            out.append(ch)
            if ch == in_q:
                in_q = None
        else:
            if ch in ("'", '"'):
                in_q = ch
                out.append(ch)
            elif ch == "#" and (i == 0 or line[i - 1].isspace()):
                break
            else:
                out.append(ch)
    return "".join(out).strip()


def _is_vuln_510_pre(ver: str) -> bool:
    v = ver.strip().lower()
    return bool(re.match(r"^5\.10(?:\.0)?[.-]?(pre\d+|rc1)(?:[.-]\d+)?$", v))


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

    has_ro_authpriv = False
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
            src = toks[2].lower() if len(toks) > 2 else ""
            if comm in ("public", "private", "community") or len(toks) <= 2 or src == "default":
                findings.append({
                    "rule_id": "SNMP-WEAK-ROCOMMUNITY",
                    "severity": "HIGH",
                    "title": "Default or unrestricted SNMPv1/v2c rocommunity",
                    "message": "Eliminate default 'public'/'private' communities and restrict source subnets.",
                    "line": lineno,
                })
        elif cmd in ("com2sec", "com2sec6"):
            # com2sec secName source community
            src = toks[2].lower() if len(toks) > 2 else ""
            comm = toks[3].strip("\"'").lower() if len(toks) > 3 else ""
            if src in ("default", "0.0.0.0/0", "::/0") or comm in ("public", "private"):
                findings.append({
                    "rule_id": "SNMP-WEAK-COM2SEC",
                    "severity": "HIGH",
                    "title": "Permissive VACM com2sec community mapping",
                    "message": "Restrict com2sec source subnet and avoid default public/private communities.",
                    "line": lineno,
                })
        elif cmd == "agentaddress":
            endpoints = [e.strip().lower() for e in " ".join(toks[1:]).split(",") if e.strip()]
            for ep in endpoints:
                if re.search(r"^(?:(?:udp|tcp)6?:)?(?:0\.0\.0\.0|\[::\]|\*|):?\d+$", ep):
                    findings.append({
                        "rule_id": "SNMP-WILDCARD-LISTEN",
                        "severity": "HIGH",
                        "title": "snmpd bound to wildcard interface",
                        "message": f"Wildcard endpoint '{ep}' exposed; bind agentAddress to loopback or management IP.",
                        "line": lineno,
                    })
                    break
        elif cmd in ("rouser", "rwuser"):
            sec_tok = toks[2].lower() if len(toks) > 2 and not toks[2].startswith("-") else ""
            if sec_tok in ("", "noauth", "auth", "authnopriv"):
                findings.append({
                    "rule_id": "SNMP-V3-WEAK-SECLEVEL",
                    "severity": "HIGH",
                    "title": "SNMPv3 user permits unencrypted noauth/authNoPriv access",
                    "message": "Explicitly specify 'priv' (authPriv) security level for all SNMPv3 users.",
                    "line": lineno,
                })
            elif sec_tok == "priv" and cmd == "rouser":
                has_ro_authpriv = True
        elif cmd == "createuser":
            if any(t.lower() in ("md5", "des") for t in toks[2:]):
                findings.append({
                    "rule_id": "SNMP-V3-WEAK-CRYPTO",
                    "severity": "HIGH",
                    "title": "SNMPv3 user configured with legacy MD5 or DES",
                    "message": "Use SHA-256/SHA-512 authentication and AES-128/AES-256 privacy.",
                    "line": lineno,
                })
        elif cmd in ("extend", "extend-sh", "exec", "sh", "pass", "pass_persist"):
            findings.append({
                "rule_id": "SNMP-EXTEND-ENABLED",
                "severity": "MEDIUM",
                "title": "SNMP command execution directive active",
                "message": "Remove unnecessary extend/exec/sh/pass directives to minimize CVE-2026-151974 impact.",
                "line": lineno,
            })

    if not has_ro_authpriv:
        findings.append({
            "rule_id": "SNMP-NO-V3-AUTHPRIV",
            "severity": "MEDIUM",
            "title": "No SNMPv3 read-only authPriv user configured",
            "message": "Provision at least one rouser with 'priv' (authPriv) security level.",
            "line": 1,
        })
    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Net-SNMP snmpd Hardening Auditor")
    ap.add_argument("config", help="Path to snmpd.conf")
    ap.add_argument("--version", default="")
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
