"""Chrony chrony.conf NTP Amplification, NTS & Command ACL Security Auditor."""
from __future__ import annotations
import ipaddress
import re
import argparse
import json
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
    "CHRONY-AMP-001": "Open NTP server ('allow all' or 0.0.0.0/0) enables NTP amplification abuse.",
    "CHRONY-CMD-001": "Remote chronyc control exposed via cmdallow or non-loopback bindcmdaddress.",
    "CHRONY-NTS-001": "No upstream NTP server/pool uses NTS (Network Time Security) authentication.",
    "CHRONY-AUTH-001": "Weak MD5/SHA1 symmetric keyfile configured without NTS.",
}


def _is_global_target(tok: str) -> bool:
    t = tok.strip().lower()
    if t in ("all", "0/0"):
        return True
    try:
        return ipaddress.ip_network(t, strict=False).prefixlen == 0
    except ValueError:
        return False


def audit_chrony_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    has_upstream = False
    has_nts = False
    first_upstream_line = 1

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = strip_inline_comment(raw, ("#", "!", ";", "%"))
        if not line:
            continue
        parts = line.split()
        cmd = parts[0].lower()
        rest = parts[1:]

        if cmd == "allow":
            if not rest or any(_is_global_target(t) for t in rest):
                findings.append({"rule_id": "CHRONY-AMP-001", "severity": "CRITICAL", "line": lineno,
                                 "message": f"Open NTP access ('{line}') permits global NTP queries / amplification."})
        elif cmd == "cmdallow":
            if not rest or any(t not in ("127.0.0.1", "::1", "localhost") for t in rest):
                findings.append({"rule_id": "CHRONY-CMD-001", "severity": "CRITICAL", "line": lineno,
                                 "message": f"Remote chronyc control allowed ('{line}'); restrict to localhost only."})
        elif cmd == "bindcmdaddress":
            if rest and rest[0] in ("0.0.0.0", "::", "::0"):
                findings.append({"rule_id": "CHRONY-CMD-001", "severity": "HIGH", "line": lineno,
                                 "message": f"bindcmdaddress exposed on wildcard {rest[0]}."})
        elif cmd in ("server", "pool"):
            if not has_upstream:
                first_upstream_line = lineno
            has_upstream = True
            if "nts" in [r.lower() for r in rest]:
                has_nts = True
        elif cmd == "keyfile":
            findings.append({"rule_id": "CHRONY-AUTH-001", "severity": "LOW", "line": lineno,
                             "message": "Legacy symmetric keyfile configured; ensure SHA256/AES-CMAC or migrate to NTS."})

    if has_upstream and not has_nts:
        findings.append({"rule_id": "CHRONY-NTS-001", "severity": "MEDIUM", "line": first_upstream_line,
                         "message": "Upstream NTP servers/pools do not enable 'nts' (Network Time Security)."})
    return findings


def main(argv=None) -> int:
    return cli_main("chrony-conf-security-auditor", audit_chrony_conf, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
