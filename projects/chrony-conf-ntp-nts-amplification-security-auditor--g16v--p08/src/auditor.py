"""Chrony chrony.conf NTP Amplification, NTS & Command-Port Auditor (V2)."""
from __future__ import annotations
import argparse
import ipaddress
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
            "tool": {"driver": {"name": tool_name, "semanticVersion": "2.0.0", "rules": list(rules_map.values())}},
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
    "CHRONY-AMP-001": "Open or wide public NTP allow directive exposes amplification surface.",
    "CHRONY-CMD-001": "Remote chronyc command port exposed (non-loopback cmdallow / bindcmdaddress).",
    "CHRONY-NTS-001": "Unauthenticated NTP upstream (server/pool/peer missing nts) or nocerttimecheck enabled.",
    "CHRONY-AUTH-001": "Legacy symmetric keyfile used without NTS.",
}


def _is_loopback_target(target: str) -> bool:
    t = target.strip().strip("[]")
    if t.startswith("/") or t in ("localhost", "127.0.0.1", "::1"):
        return True
    try:
        net = ipaddress.ip_network(t, strict=False)
        return net.is_loopback
    except ValueError:
        return False


def _is_wide_or_public_allow(tokens: List[str]) -> bool:
    if len(tokens) == 1 or tokens[1].lower() == "all":
        return True
    target = tokens[1] if tokens[1].lower() != "all" else (tokens[2] if len(tokens) > 2 else "")
    if not target:
        return True
    try:
        net = ipaddress.ip_network(target, strict=False)
        if net.prefixlen <= 4:
            return True
        if not (net.is_private or net.is_loopback or net.is_link_local):
            return True
    except ValueError:
        return False
    return False


def audit_chrony_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    cmdport_disabled = False
    has_any_nts = False
    keyfile_line = None

    # First pass for cmdport 0
    for raw in text.splitlines():
        s = raw.strip()
        if not s or s[0] in ("#", "!", ";", "%"):
            continue
        s = strip_inline_comment(s, ("#", "!", ";"))
        toks = s.split()
        if len(toks) >= 2 and toks[0].lower() == "cmdport" and toks[1] == "0":
            cmdport_disabled = True

    for lineno, raw in enumerate(text.splitlines(), start=1):
        s = raw.strip()
        if not s or s[0] in ("#", "!", ";", "%"):
            continue
        # Only strip #, !, ; inline (never % to preserve IPv6 zone IDs like fe80::1%eth0)
        line = strip_inline_comment(s, ("#", "!", ";"))
        if not line:
            continue
        tokens = line.split()
        cmd = tokens[0].lower()

        if cmd == "allow" and _is_wide_or_public_allow(tokens):
            findings.append({"rule_id": "CHRONY-AMP-001", "severity": "HIGH", "line": lineno,
                             "message": f"Overly broad/public NTP allow directive: '{line}'."})
        elif cmd == "cmdallow" and not cmdport_disabled:
            target = tokens[1] if len(tokens) > 1 else "all"
            if target.lower() == "all" and len(tokens) > 2:
                target = tokens[2]
            if not _is_loopback_target(target):
                findings.append({"rule_id": "CHRONY-CMD-001", "severity": "CRITICAL", "line": lineno,
                                 "message": f"Remote chronyc command access permitted: '{line}'."})
        elif cmd == "bindcmdaddress" and not cmdport_disabled and len(tokens) > 1:
            if not _is_loopback_target(tokens[1]):
                findings.append({"rule_id": "CHRONY-CMD-001", "severity": "HIGH", "line": lineno,
                                 "message": f"Command socket bound to non-loopback address: {tokens[1]}."})
        elif cmd in ("server", "pool", "peer"):
            low_toks = [t.lower() for t in tokens[1:]]
            if "nts" in low_toks:
                has_any_nts = True
            else:
                findings.append({"rule_id": "CHRONY-NTS-001", "severity": "MEDIUM", "line": lineno,
                                 "message": f"Unauthenticated NTP upstream missing 'nts': '{line}'."})
        elif cmd == "nocerttimecheck" and len(tokens) > 1 and tokens[1] != "0":
            findings.append({"rule_id": "CHRONY-NTS-001", "severity": "MEDIUM", "line": lineno,
                             "message": "nocerttimecheck enabled (disables NTS certificate validity checks)."})
        elif cmd == "keyfile":
            keyfile_line = lineno

    if keyfile_line is not None and not has_any_nts:
        findings.append({"rule_id": "CHRONY-AUTH-001", "severity": "LOW", "line": keyfile_line,
                         "message": "Legacy symmetric keyfile used without NTS; prefer NTS (RFC 8915)."})
    return findings


def main(argv=None) -> int:
    return cli_main("chrony-conf-security-auditor", audit_chrony_conf, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
