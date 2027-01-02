#!/usr/bin/env python3
"""CoreDNS Corefile security & resilience auditor (V2 hardened brace-scoped parser)."""

import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path
from typing import Dict, List


SEV_ORDER = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}


def _strip_inline_comment(line: str, markers=("#",)) -> str:
    in_q = None
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_q:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == in_q:
                in_q = None
        else:
            if ch in ("'", '"'):
                in_q = ch
            else:
                for m in markers:
                    if line.startswith(m, i):
                        return line[:i].strip()
        i += 1
    return line.strip()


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
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(rules.values())}},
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
    """Parse CoreDNS server blocks and per-plugin sub-blocks, supporting single-line blocks."""
    # Expand braces onto separate tokens per line while preserving line numbers
    tokens = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        s = _strip_inline_comment(raw, markers=("#",))
        if not s:
            continue
        # Split on { and } while keeping them
        parts = re.split(r"(\{|\})", s)
        for p in parts:
            p = p.strip()
            if p:
                tokens.append((lineno, p))

    blocks = []
    i = 0
    n = len(tokens)
    while i < n:
        ln, tok = tokens[i]
        if tok in ("{", "}"):
            i += 1
            continue
        # Look ahead for '{'
        if i + 1 < n and tokens[i + 1][1] == "{":
            header = tok
            i += 2
            depth = 1
            plugins = []
            while i < n and depth > 0:
                pln, ptok = tokens[i]
                if ptok == "}":
                    depth -= 1
                    i += 1
                    continue
                if ptok == "{":
                    depth += 1
                    i += 1
                    continue
                # Plugin statement at depth 1
                sub_lines = []
                if i + 1 < n and tokens[i + 1][1] == "{":
                    i += 2
                    sdepth = 1
                    while i < n and sdepth > 0:
                        sln, stok = tokens[i]
                        if stok == "{":
                            sdepth += 1
                        elif stok == "}":
                            sdepth -= 1
                        else:
                            sub_lines.append((sln, stok))
                        i += 1
                else:
                    i += 1
                words = ptok.split()
                if words:
                    plugins.append({
                        "line": pln,
                        "name": words[0].lower(),
                        "args": words[1:],
                        "sub_lines": sub_lines,
                        "sub_text": "\n".join(x[1] for x in sub_lines),
                    })
            blocks.append({"header": header, "line": ln, "plugins": plugins})
        else:
            i += 1
    return blocks


def _is_ip_target(endpoint: str) -> bool:
    host = endpoint.replace("tls://", "").split("@", 1)[0]
    if host.startswith("["):
        host = host.split("]", 1)[0].lstrip("[")
    else:
        host = host.split(":", 1)[0]
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def audit_corefile(text: str) -> List[Dict]:
    findings: List[Dict] = []
    blocks = _parse_corefile_blocks(text)
    if not blocks:
        findings.append({"rule_id": "COREDNS-PARSE-001", "severity": "MEDIUM", "line": 1, "message": "No valid CoreDNS server blocks found in Corefile."})
        return findings

    for blk in blocks:
        header = blk["header"]
        plugins = blk["plugins"]
        pnames = {p["name"] for p in plugins}

        if "import" in pnames:
            iln = next(p["line"] for p in plugins if p["name"] == "import")
            findings.append({"rule_id": "COREDNS-IMPORT-001", "severity": "LOW", "line": iln, "message": "External 'import' directive detected; verify imported snippets separately."})

        if "forward" in pnames and "loop" not in pnames:
            fline = next(p["line"] for p in plugins if p["name"] == "forward")
            findings.append({"rule_id": "COREDNS-LOOP-001", "severity": "HIGH", "line": fline, "message": f"Server block '{header}' uses 'forward' without 'loop' plugin (risk of forwarding loop DoS)."})

        # Check root open recursion with strict ACL validation
        if re.search(r"(^|\s)\.(:\d+)?(\s|$)", header) and "forward" in pnames:
            acls = [p for p in plugins if p["name"] == "acl"]
            fline = next(p["line"] for p in plugins if p["name"] == "forward")
            if not acls:
                findings.append({"rule_id": "COREDNS-REC-001", "severity": "HIGH", "line": fline, "message": f"Root block '{header}' forwards queries without an 'acl' plugin; risk of open DNS resolver/amplification."})
            else:
                for acl_p in acls:
                    st = acl_p["sub_text"]
                    has_deny = bool(re.search(r"\b(block|drop|filter)\b", st))
                    allows_any = bool(re.search(r"\ballow\s+net\s+(0\.0\.0\.0/0|::/0|\*)\b", st))
                    if not has_deny or allows_any:
                        findings.append({"rule_id": "COREDNS-REC-002", "severity": "HIGH", "line": acl_p["line"], "message": "ACL plugin lacks terminal 'block'/'drop' rule or permits 0.0.0.0/0, leaving open recursion exposed."})

        for p in plugins:
            ln, pname, args, sub_text = p["line"], p["name"], p["args"], p["sub_text"]
            if pname == "transfer":
                if any(a == "*" for a in args) or re.search(r"\bto\s+\*", sub_text):
                    findings.append({"rule_id": "COREDNS-AXFR-001", "severity": "CRITICAL", "line": ln, "message": "Unrestricted AXFR zone transfer ('transfer ... to *') leaks full internal DNS records."})
            elif pname == "prometheus":
                addr = args[0] if args else ":9153"
                if addr.startswith((":", "0.0.0.0:", "[::]:")):
                    findings.append({"rule_id": "COREDNS-BIND-001", "severity": "MEDIUM", "line": ln, "message": f"Prometheus metrics endpoint '{addr}' exposed on all interfaces; bind to localhost or internal IP."})
            elif pname == "health":
                addr = args[0] if args else ":8080"
                if addr.startswith((":", "0.0.0.0:", "[::]:")):
                    findings.append({"rule_id": "COREDNS-BIND-002", "severity": "LOW", "line": ln, "message": f"Health endpoint '{addr}' bound to wildcard interface."})
            elif pname == "forward":
                tls_eps = [a for a in args if a.startswith("tls://")]
                if tls_eps:
                    has_sni = "tls_servername" in sub_text or all("@" in ep or not _is_ip_target(ep) for ep in tls_eps)
                    if not has_sni:
                        findings.append({"rule_id": "COREDNS-TLS-001", "severity": "HIGH", "line": ln, "message": "DNS-over-TLS forwarder to IP lacks 'tls_servername' or '@sni', disabling upstream hostname verification."})

            if pname in ("tls", "forward", "transfer", "grpc"):
                if re.search(r"\b(tls_insecure_skip_verify|insecure)\b", sub_text) or any(a in ("tls_insecure_skip_verify", "insecure") for a in args):
                    findings.append({"rule_id": "COREDNS-TLS-002", "severity": "CRITICAL", "line": ln, "message": f"Plugin '{pname}' disables TLS certificate verification."})

        if "forward" in pnames and "cache" not in pnames:
            findings.append({"rule_id": "COREDNS-PERF-001", "severity": "LOW", "line": blk["line"], "message": f"Block '{header}' forwards without 'cache' plugin, amplifying upstream load."})

    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("coredns-auditor", audit_corefile))
