#!/usr/bin/env python3
"""CoreDNS Corefile security & resilience auditor."""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List


SEV_ORDER = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}


def to_sarif(tool_name: str, findings: list, filepath: str) -> dict:
    rules = {}
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "shortDescription": {"text": f["message"]},
                "properties": {"severity": f["severity"]},
            }
        results.append({
            "ruleId": rid,
            "level": SARIF_LEVEL.get(f["severity"], "warning"),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": filepath},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0", "rules": list(rules.values())}},
            "results": results,
        }],
    }


def run_cli(tool_name: str, audit_fn, argv=None) -> int:
    parser = argparse.ArgumentParser(description=f"{tool_name} security configuration auditor")
    parser.add_argument("config_file", help="Path to configuration file to audit")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on", choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"], default=None)
    args = parser.parse_args(argv)
    p = Path(args.config_file)
    if not p.is_file():
        print(f"Error: file not found: {args.config_file}", file=sys.stderr)
        return 2
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
        findings = audit_fn(text)
    except Exception as exc:
        print(f"Error parsing {args.config_file}: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps({"file": str(p), "findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, findings, str(p)), indent=2))
    else:
        if not findings:
            print(f"[OK] {p}: no security issues detected.")
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")

    if args.fail_on:
        thresh = SEV_ORDER[args.fail_on]
        if any(SEV_ORDER.get(f["severity"], 0) >= thresh for f in findings):
            return 1
    return 0


def _parse_corefile_blocks(text: str) -> List[Dict]:
    blocks = []
    cur = None
    depth = 0
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = re.sub(r"#.*$", "", raw).strip()
        if not line:
            continue
        if cur is None:
            if "{" in line:
                header = line.split("{", 1)[0].strip()
                cur = {"header": header, "line": lineno, "plugins": [], "raw_lines": []}
                depth = line.count("{") - line.count("}")
                if depth <= 0:
                    blocks.append(cur)
                    cur = None
            continue
        if depth == 1 and not line.startswith("}"):
            tok = line.split()
            if tok:
                cur["plugins"].append((lineno, tok[0].lower(), tok[1:], line))
        cur["raw_lines"].append((lineno, line))
        depth += line.count("{") - line.count("}")
        if depth <= 0:
            blocks.append(cur)
            cur = None
    return blocks


def audit_corefile(text: str) -> List[Dict]:
    findings: List[Dict] = []
    blocks = _parse_corefile_blocks(text)
    if not blocks:
        findings.append({"rule_id": "COREDNS-PARSE-001", "severity": "MEDIUM", "line": 1, "message": "No valid CoreDNS server blocks found in Corefile."})
        return findings

    for blk in blocks:
        header = blk["header"]
        pnames = {p[1] for p in blk["plugins"]}
        raw_text = "\n".join(x[1] for x in blk["raw_lines"])

        if "forward" in pnames and "loop" not in pnames:
            fline = next(p[0] for p in blk["plugins"] if p[1] == "forward")
            findings.append({"rule_id": "COREDNS-LOOP-001", "severity": "HIGH", "line": fline, "message": f"Server block '{header}' uses 'forward' without 'loop' plugin (risk of forwarding loop DoS)."})

        if re.search(r"(^|\s)\.(:\d+)?(\s|$)", header) and "forward" in pnames and "acl" not in pnames:
            fline = next(p[0] for p in blk["plugins"] if p[1] == "forward")
            findings.append({"rule_id": "COREDNS-REC-001", "severity": "HIGH", "line": fline, "message": f"Root block '{header}' forwards queries without an 'acl' plugin; risk of open DNS resolver/amplification."})

        for ln, pname, args, full in blk["plugins"]:
            if pname == "transfer":
                if any(a == "*" for a in args) or re.search(r"\bto\s+\*", raw_text):
                    findings.append({"rule_id": "COREDNS-AXFR-001", "severity": "CRITICAL", "line": ln, "message": "Unrestricted AXFR zone transfer ('transfer ... to *') leaks full internal DNS records."})
            if pname == "prometheus":
                addr = args[0] if args else ":9153"
                if addr.startswith(":") or addr.startswith("0.0.0.0:") or addr.startswith("[::]:"):
                    findings.append({"rule_id": "COREDNS-BIND-001", "severity": "MEDIUM", "line": ln, "message": f"Prometheus metrics endpoint '{addr}' exposed on all interfaces; bind to localhost or internal IP."})
            if pname == "health" and args:
                addr = args[0]
                if addr.startswith(":") or addr.startswith("0.0.0.0:"):
                    findings.append({"rule_id": "COREDNS-BIND-002", "severity": "LOW", "line": ln, "message": f"Health endpoint '{addr}' bound to wildcard interface."})
            if pname == "forward":
                if any("tls://" in a for a in args) and "tls_servername" not in raw_text:
                    findings.append({"rule_id": "COREDNS-TLS-001", "severity": "HIGH", "line": ln, "message": "DNS-over-TLS forwarder lacks 'tls_servername', disabling upstream hostname verification."})

        if "tls_insecure_skip_verify" in raw_text or "insecure" in raw_text.split():
            findings.append({"rule_id": "COREDNS-TLS-002", "severity": "CRITICAL", "line": blk["line"], "message": f"Block '{header}' disables TLS certificate verification."})

        if "forward" in pnames and "cache" not in pnames:
            findings.append({"rule_id": "COREDNS-PERF-001", "severity": "LOW", "line": blk["line"], "message": f"Block '{header}' forwards without 'cache' plugin, amplifying upstream load."})

    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("coredns-auditor", audit_corefile))
