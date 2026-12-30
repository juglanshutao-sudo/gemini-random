"""BIND 9 named.conf DNS Security Auditor V2 (quote-aware lexer, ACL expansion, CIDR matching, controls/TSIG)."""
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


def strip_inline_comment(line: str, markers=("#",), preserve_hash_after_nonspace: bool = False) -> str:
    in_single = False
    in_double = False
    escaped = False
    for i, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and (in_single or in_double):
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif not in_single and not in_double:
            for m in markers:
                if line.startswith(m, i):
                    if m == "#" and preserve_hash_after_nonspace and i > 0 and not line[i - 1].isspace():
                        continue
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
    "BIND-REC-001": "allow-recursion permits global Internet clients (open resolver).",
    "BIND-REC-002": "allow-query-cache permits global Internet clients.",
    "BIND-REC-003": "recursion yes enabled without allow-recursion restriction in block.",
    "BIND-AXFR-001": "allow-transfer permits unrestricted zone transfers (AXFR).",
    "BIND-DDNS-001": "allow-update permits unauthenticated dynamic DNS updates.",
    "BIND-DNSSEC-001": "dnssec-validation is disabled.",
    "BIND-INFO-001": "version directive omitted (discloses BIND version via CHAOS TXT).",
    "BIND-INFO-002": "version string discloses BIND version metadata.",
    "BIND-CTRL-001": "rndc controls inet listener exposed on wildcard address.",
    "BIND-TSIG-001": "Weak TSIG algorithm (hmac-md5) configured.",
}


def _strip_bind_comments_quote_aware(text: str) -> str:
    """Single-pass quote-aware comment stripper preserving line numbers."""
    out = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                i += 1
                out.append(text[i])
            elif ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i < n and not (text[i] == "*" and i + 1 < n and text[i + 1] == "/"):
                if text[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
        elif (ch == "/" and i + 1 < n and text[i + 1] == "/") or ch == "#":
            while i < n and text[i] != "\n":
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _is_open_acl_body(body: str, acl_map: Dict[str, str], depth: int = 0) -> bool:
    if depth > 4:
        return False
    tokens = [t.strip().strip('"') for t in body.split(";") if t.strip()]
    for tok in tokens:
        tlow = tok.lower()
        if tlow.startswith("!"):
            continue
        if tlow == "any":
            return True
        if tlow in acl_map and _is_open_acl_body(acl_map[tlow], acl_map, depth + 1):
            return True
        try:
            if ipaddress.ip_network(tlow, strict=False).prefixlen == 0:
                return True
        except ValueError:
            pass
    return False


def audit_named_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    cleaned = _strip_bind_comments_quote_aware(text)

    def line_of(pos: int) -> int:
        return cleaned.count("\n", 0, pos) + 1

    # Collect named ACLs
    acl_map: Dict[str, str] = {}
    for m in re.finditer(r'\bacl\s+"?([a-zA-Z0-9_.-]+)"?\s*\{([^}]*)\}', cleaned, re.I):
        acl_map[m.group(1).lower()] = m.group(2)

    for directive, rid, sev, msg in [
        ("allow-recursion", "BIND-REC-001", "CRITICAL", "allow-recursion permits global Internet (open DNS resolver)."),
        ("allow-query-cache", "BIND-REC-002", "HIGH", "allow-query-cache permits global Internet clients."),
        ("allow-transfer", "BIND-AXFR-001", "CRITICAL", "allow-transfer permits unrestricted zone transfers (AXFR)."),
        ("allow-update", "BIND-DDNS-001", "CRITICAL", "allow-update permits unauthenticated dynamic DNS updates."),
    ]:
        for m in re.finditer(rf"\b{directive}\s*\{{([^}}]*)\}}", cleaned, re.I):
            if _is_open_acl_body(m.group(1), acl_map):
                findings.append({"rule_id": rid, "severity": sev, "line": line_of(m.start()), "message": msg})

    for m in re.finditer(r"\bdnssec-validation\s+([a-zA-Z0-9_-]+)\s*;", cleaned, re.I):
        if m.group(1).lower() == "no":
            findings.append({"rule_id": "BIND-DNSSEC-001", "severity": "HIGH", "line": line_of(m.start()),
                             "message": "dnssec-validation no; disables DNSSEC signature verification."})

    # Per-block check for options/view containing recursion yes without allow-recursion
    for blk in re.finditer(r"\b(options|view\s+[^\{]+)\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}", cleaned, re.I):
        body = blk.group(2)
        rec_m = re.search(r"\brecursion\s+yes\s*;", body, re.I)
        if rec_m and not re.search(r"\ballow-recursion\s*\{", body, re.I):
            findings.append({"rule_id": "BIND-REC-003", "severity": "HIGH", "line": line_of(blk.start(2) + rec_m.start()),
                             "message": "recursion yes; in block without explicit allow-recursion ACL."})

    # Controls inet wildcard check
    for m in re.finditer(r"\binet\s+(\*|0\.0\.0\.0|::)\b", cleaned, re.I):
        findings.append({"rule_id": "BIND-CTRL-001", "severity": "HIGH", "line": line_of(m.start()),
                         "message": f"controls inet listener exposed on wildcard ({m.group(1)})."})

    # Weak TSIG hmac-md5 check
    for m in re.finditer(r"\balgorithm\s+hmac-md5\b", cleaned, re.I):
        findings.append({"rule_id": "BIND-TSIG-001", "severity": "HIGH", "line": line_of(m.start()),
                         "message": "Weak TSIG algorithm hmac-md5 configured; use hmac-sha256."})

    ver_matches = list(re.finditer(r'\bversion\s+(?:"([^"]*)"|([a-zA-Z0-9_.-]+))\s*;', cleaned, re.I))
    if not ver_matches:
        findings.append({"rule_id": "BIND-INFO-001", "severity": "LOW", "line": 1,
                         "message": "No 'version none;' directive; CHAOS TXT version.bind exposes BIND version."})
    else:
        for vm in ver_matches:
            if vm.group(1) is not None and re.search(r"\b(bind|\d+\.\d+)\b", vm.group(1), re.I):
                findings.append({"rule_id": "BIND-INFO-002", "severity": "LOW", "line": line_of(vm.start()),
                                 "message": f"version \"{vm.group(1)}\" reveals BIND version info; set 'version none;'."})

    return findings


def main(argv=None) -> int:
    return cli_main("bind-named-conf-security-auditor", audit_named_conf, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
