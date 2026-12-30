#!/usr/bin/env python3
"""Static security auditor for BIND 9 named.conf (recursion, AXFR, DDNS, DNSSEC, version)."""

import re
from pathlib import Path
from typing import Dict, List


SEV_ORDER = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"INFO": "note", "LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}


def strip_inline_comment(line: str, markers=("#",)) -> str:
    in_sq = False
    in_dq = False
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif not in_sq and not in_dq:
            for m in markers:
                if line.startswith(m, i):
                    return line[:i].strip()
        i += 1
    return line.strip()


def to_sarif(tool_name: str, file_path: str, findings):
    rules = {}
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "shortDescription": {"text": f["message"]},
                "defaultConfiguration": {"level": SARIF_LEVEL.get(f["severity"], "warning")},
            }
        results.append({
            "ruleId": rid,
            "level": SARIF_LEVEL.get(f["severity"], "warning"),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": file_path},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "rules": list(rules.values())}},
            "results": results,
        }],
    }


def cli_main(tool_name: str, audit_fn):
    import argparse, json, sys
    ap = argparse.ArgumentParser(description=tool_name)
    ap.add_argument("config_path", help="Path to configuration file")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    ap.add_argument("--fail-on", choices=["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default="HIGH")
    args = ap.parse_args()
    p = Path(args.config_path)
    if not p.is_file():
        print(f"Error: file not found: {args.config_path}", file=sys.stderr)
        sys.exit(2)
    text = p.read_text(encoding="utf-8", errors="replace")
    findings = audit_fn(text)
    if args.format == "json":
        print(json.dumps({"tool": tool_name, "file": args.config_path, "findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, args.config_path, findings), indent=2))
    else:
        if not findings:
            print(f"[{tool_name}] PASS: 0 security findings in {args.config_path}")
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")
    if args.fail_on != "NONE":
        thresh = SEV_ORDER[args.fail_on]
        if any(SEV_ORDER.get(f["severity"], 0) >= thresh for f in findings):
            sys.exit(1)
    sys.exit(0)



def _strip_bind_comments(text: str) -> str:
    # Remove /* ... */ block comments while preserving line count
    def _repl(m):
        return "\n" * m.group(0).count("\n")
    no_blk = re.sub(r"/\*.*?\*/", _repl, text, flags=re.S)
    lines = []
    for raw in no_blk.splitlines():
        lines.append(strip_inline_comment(raw, ("//", "#")))
    return "\n".join(lines)


def audit_named_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    cleaned = _strip_bind_comments(text)

    def line_of(pos: int) -> int:
        return cleaned.count("\n", 0, pos) + 1

    # Check allow-recursion { any; }
    for m in re.finditer(r"\ballow-recursion\s*\{([^}]*)\}", cleaned, re.I):
        if re.search(r"\bany\b", m.group(1), re.I):
            findings.append({"rule_id": "BIND-REC-001", "severity": "CRITICAL", "line": line_of(m.start()),
                             "message": "allow-recursion { any; } creates an open DNS resolver vulnerable to amplification DDoS."})

    # Check allow-query-cache { any; }
    for m in re.finditer(r"\ballow-query-cache\s*\{([^}]*)\}", cleaned, re.I):
        if re.search(r"\bany\b", m.group(1), re.I):
            findings.append({"rule_id": "BIND-REC-002", "severity": "HIGH", "line": line_of(m.start()),
                             "message": "allow-query-cache { any; } exposes DNS cache to arbitrary external clients."})

    # Check allow-transfer { any; }
    for m in re.finditer(r"\ballow-transfer\s*\{([^}]*)\}", cleaned, re.I):
        if re.search(r"\bany\b", m.group(1), re.I):
            findings.append({"rule_id": "BIND-AXFR-001", "severity": "CRITICAL", "line": line_of(m.start()),
                             "message": "allow-transfer { any; } permits unrestricted AXFR zone transfers."})

    # Check allow-update { any; }
    for m in re.finditer(r"\ballow-update\s*\{([^}]*)\}", cleaned, re.I):
        if re.search(r"\bany\b", m.group(1), re.I):
            findings.append({"rule_id": "BIND-DDNS-001", "severity": "CRITICAL", "line": line_of(m.start()),
                             "message": "allow-update { any; } permits unauthenticated dynamic DNS record modification."})

    # Check dnssec-validation no
    for m in re.finditer(r"\bdnssec-validation\s+([a-zA-Z0-9_-]+)\s*;", cleaned, re.I):
        if m.group(1).lower() == "no":
            findings.append({"rule_id": "BIND-DNSSEC-001", "severity": "HIGH", "line": line_of(m.start()),
                             "message": "dnssec-validation no disables DNSSEC cryptographic validation."})

    # Check recursion yes without explicit allow-recursion
    rec_yes = re.search(r"\brecursion\s+yes\s*;", cleaned, re.I)
    if rec_yes and not re.search(r"\ballow-recursion\s*\{", cleaned, re.I):
        findings.append({"rule_id": "BIND-REC-003", "severity": "HIGH", "line": line_of(rec_yes.start()),
                         "message": "recursion yes enabled without an explicit allow-recursion ACL."})

    # Check version hiding
    ver_m = re.search(r'\bversion\s+(?:"([^"]*)"|([a-zA-Z0-9_.-]+))\s*;', cleaned, re.I)
    if not ver_m:
        findings.append({"rule_id": "BIND-INFO-001", "severity": "LOW", "line": 1,
                         "message": 'version directive omitted; set version "not disclosed"; to hide BIND version.'})
    elif ver_m.group(1) is not None and re.search(r"bind|\d+\.\d+", ver_m.group(1), re.I):
        findings.append({"rule_id": "BIND-INFO-002", "severity": "LOW", "line": line_of(ver_m.start()),
                         "message": f'version "{ver_m.group(1)}" discloses software version metadata.'})

    return findings


if __name__ == "__main__":
    cli_main("bind-named-conf-security-auditor", audit_named_conf)
