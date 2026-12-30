"""Keepalived keepalived.conf VRRP Auth, Script Security & Privilege Drop Auditor."""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List


SEV_ORDER = {"NONE": 0, "INFO": 1, "LOW": 2, "MEDIUM": 3, "HIGH": 4, "CRITICAL": 5}
SARIF_LEVEL = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note", "INFO": "note"}
SARIF_SEC_SCORE = {"CRITICAL": "9.0", "HIGH": "7.5", "MEDIUM": "5.0", "LOW": "3.0", "INFO": "1.0"}


def strip_inline_comment(line: str, markers=("#",)) -> str:
    in_s, in_d, esc = False, False, False
    for i, ch in enumerate(line):
        if esc:
            esc = False
            continue
        if ch == "\\" and (in_s or in_d):
            esc = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif not in_s and not in_d:
            for m in markers:
                if line.startswith(m, i):
                    return line[:i].strip()
    return line.strip()


def to_sarif(tool_name: str, config_path: str, findings: List[Dict], rule_catalog: Dict[str, str]) -> Dict:
    rules_map = {}
    results = []
    uri = Path(config_path).as_posix()
    for f in findings:
        rid = f["rule_id"]
        sev = f["severity"]
        if rid not in rules_map:
            rules_map[rid] = {
                "id": rid,
                "shortDescription": {"text": rule_catalog.get(rid, f["message"])},
                "properties": {"security-severity": SARIF_SEC_SCORE.get(sev, "5.0")},
            }
        results.append({
            "ruleId": rid,
            "level": SARIF_LEVEL.get(sev, "warning"),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": uri},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "semanticVersion": "1.0.0", "rules": list(rules_map.values())}},
            "results": results,
        }],
    }


def cli_main(tool_name: str, audit_fn, rule_catalog: Dict[str, str], argv=None) -> int:
    parser = argparse.ArgumentParser(description=f"{tool_name} - Static Security Configuration Auditor")
    parser.add_argument("config_file", help="Path to configuration file to audit")
    parser.add_argument("--format", choices=["json", "sarif", "text"], default="text")
    parser.add_argument("--fail-on", choices=["NONE", "INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default="HIGH")
    args = parser.parse_args(argv)
    p = Path(args.config_file)
    if not p.is_file():
        print(f"Error: file not found: {args.config_file}", file=sys.stderr)
        return 2
    text = p.read_text(encoding="utf-8", errors="replace")
    findings = audit_fn(text)
    if args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, args.config_file, findings, rule_catalog), indent=2))
    elif args.format == "json":
        print(json.dumps({"tool": tool_name, "file": args.config_file, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")
        if not findings:
            print("OK: no security findings.")
    thresh = SEV_ORDER[args.fail_on]
    if thresh > 0 and any(SEV_ORDER.get(f["severity"], 0) >= thresh for f in findings):
        return 1
    return 0


RULE_CATALOG = {
    "KEEPALIVED-SCRIPT-001": "enable_script_security omitted in global_defs (allows writable root scripts).",
    "KEEPALIVED-SCRIPT-002": "script_user omitted or set to root for vrrp_script/notify execution.",
    "KEEPALIVED-AUTH-001": "Weak/default VRRP PASS authentication or cleartext short password.",
    "KEEPALIVED-NET-001": "vrrp_instance missing unicast_peer (relies on spoofable multicast VRRP).",
    "KEEPALIVED-STRICT-001": "vrrp_strict omitted or accept/nopreempt hygiene warning.",
}


def audit_keepalived_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    clean_lines = [strip_inline_comment(raw, ("#", "!")) for raw in text.splitlines()]
    full = "\n".join(clean_lines)
    low = full.lower()

    def ln(pos: int) -> int:
        return full[:pos].count("\n") + 1

    has_scripts = bool(re.search(r"\b(vrrp_script|notify_master|notify_backup|notify_fault|notify)\b", low))
    has_script_sec = bool(re.search(r"\benable_script_security\b", low))
    if has_scripts and not has_script_sec:
        findings.append({"rule_id": "KEEPALIVED-SCRIPT-001", "severity": "CRITICAL", "line": 1,
                         "message": "Scripts configured without global_defs enable_script_security (root privilege escalation risk)."})

    m_su = re.search(r"\bscript_user\s+(\S+)", low)
    if has_scripts and (not m_su or m_su.group(1) in ("root", "0")):
        findings.append({"rule_id": "KEEPALIVED-SCRIPT-002", "severity": "HIGH", "line": ln(m_su.start()) if m_su else 1,
                         "message": "script_user missing or set to root; drop to dedicated unprivileged user."})

    for m in re.finditer(r"\bauth_type\s+pass\b", low):
        findings.append({"rule_id": "KEEPALIVED-AUTH-001", "severity": "MEDIUM", "line": ln(m.start()),
                         "message": "VRRP auth_type PASS transmits cleartext 8-byte password (deprecated in RFC 5798); prefer unicast + IPsec/AH."})

    for m in re.finditer(r"\bauth_pass\s+(\S+)", low):
        pw = m.group(1).strip('"')
        if pw in ("1111", "1234", "12345678", "password", "secret", "keepalived"):
            findings.append({"rule_id": "KEEPALIVED-AUTH-001", "severity": "HIGH", "line": ln(m.start()),
                             "message": f"Default/weak VRRP auth_pass '{pw}' detected."})

    for m in re.finditer(r"\bvrrp_instance\s+\S+\s*\{", low):
        end = full.find("}", m.end())
        blk = low[m.end():end if end != -1 else len(low)]
        if "unicast_peer" not in blk:
            findings.append({"rule_id": "KEEPALIVED-NET-001", "severity": "MEDIUM", "line": ln(m.start()),
                             "message": "vrrp_instance uses multicast without unicast_peer restriction."})

    return findings


def main(argv=None) -> int:
    return cli_main("keepalived-conf-security-auditor", audit_keepalived_conf, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
