"""Varnish VCL Cache Poisoning, PURGE/BAN ACL & Auth-Caching Auditor (V2)."""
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
    "VARNISH-ACL-001": "PURGE/BAN handler missing client.ip ACL or ACL allows wildcard /0.",
    "VARNISH-POISON-001": "Cache-poisoning header referenced without per-header unset/set/hash_data sanitization.",
    "VARNISH-POISON-002": "X-Forwarded-For appended instead of overwritten from client.ip.",
    "VARNISH-CACHE-001": "Authorization/Cookie stripped before lookup or Set-Cookie cached without pass.",
    "VARNISH-INFO-001": "vcl_deliver does not strip X-Varnish/Via/Server fingerprinting headers.",
}


def _strip_vcl_comments(text: str) -> str:
    """Quote-aware VCL comment stripper preserving "..." and {"..."} string literals."""
    out = []
    i, n = 0, len(text)
    in_str, in_long = False, False
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if in_long:
            if ch == '"' and nxt == "}":
                out.append('"')
                out.append("}")
                in_long = False
                i += 2
            else:
                out.append(ch)
                i += 1
        elif in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
        else:
            if ch == "{" and nxt == '"':
                out.append('{"')
                in_long = True
                i += 2
            elif ch == '"':
                out.append(ch)
                in_str = True
                i += 1
            elif ch == "/" and nxt == "*":
                end = text.find("*/", i + 2)
                if end == -1:
                    break
                out.append("\n" * text[i:end + 2].count("\n"))
                i = end + 2
            elif (ch == "/" and nxt == "/") or ch == "#":
                end = text.find("\n", i)
                if end == -1:
                    break
                i = end
            else:
                out.append(ch)
                i += 1
    return "".join(out)


def _extract_brace_block(text: str, open_pos: int) -> str:
    depth = 0
    for i in range(open_pos, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[open_pos + 1:i]
    return text[open_pos + 1:]


def audit_varnish_vcl(text: str) -> List[Dict]:
    findings: List[Dict] = []
    clean = _strip_vcl_comments(text)

    # Check ACL definitions for wildcard /0
    for m in re.finditer(r"\bacl\s+(\w+)\s*\{", clean, re.I):
        blk = _extract_brace_block(clean, m.end() - 1)
        if re.search(r'"(?:0\.0\.0\.0|::)"\s*/\s*0', blk):
            ln = clean[:m.start()].count("\n") + 1
            findings.append({"rule_id": "VARNISH-ACL-001", "severity": "CRITICAL", "line": ln,
                             "message": f"ACL '{m.group(1)}' permits wildcard /0 network."})

    # Check PURGE / BAN handling (both == and ~ regex, ACL before or inside block)
    for m in re.finditer(r'req\.method\s*(?:==|~)\s*"[^"]*(?:PURGE|BAN)[^"]*"|\bban\s*\(', clean, re.I):
        ln = clean[:m.start()].count("\n") + 1
        # Inspect enclosing if-statement header + body (160 chars before, matching brace block after)
        pre_ctx = clean[max(0, m.start() - 160):m.start()]
        brace_idx = clean.find("{", m.end())
        body_ctx = _extract_brace_block(clean, brace_idx) if brace_idx != -1 and brace_idx - m.end() < 120 else clean[m.end():m.end() + 260]
        if not re.search(r"client\.ip\s*(?:~|!~)\s*\w+", pre_ctx + " " + body_ctx, re.I):
            findings.append({"rule_id": "VARNISH-ACL-001", "severity": "CRITICAL", "line": ln,
                             "message": "PURGE/BAN handler lacks client.ip ACL restriction."})

    # Per-header cache-poisoning check
    poison_headers = [
        "X-Forwarded-Host", "X-Original-URL", "X-Rewrite-URL", "X-Host",
        "X-Forwarded-Scheme", "X-Forwarded-Proto", "X-HTTP-Host-Override", "Forwarded",
    ]
    for hdr in poison_headers:
        pat = re.compile(rf"\breq\.http\.{re.escape(hdr)}\b", re.I)
        for m in pat.finditer(clean):
            ln = clean[:m.start()].count("\n") + 1
            line_txt = clean.splitlines()[ln - 1] if ln <= len(clean.splitlines()) else ""
            if re.search(rf"\b(unset|set)\s+req\.http\.{re.escape(hdr)}\b|hash_data\s*\(\s*req\.http\.{re.escape(hdr)}", line_txt, re.I):
                continue
            # Check if this specific header is sanitized elsewhere
            sanitized = bool(re.search(rf"\b(?:unset|set)\s+req\.http\.{re.escape(hdr)}\b|hash_data\s*\([^)]*req\.http\.{re.escape(hdr)}", clean, re.I))
            if not sanitized:
                findings.append({"rule_id": "VARNISH-POISON-001", "severity": "HIGH", "line": ln,
                                 "message": f"req.http.{hdr} referenced without unset/set/hash_data sanitization (cache poisoning risk)."})
                break

    if re.search(r"set\s+req\.http\.X-Forwarded-For\s*=\s*req\.http\.X-Forwarded-For\s*\+", clean, re.I):
        ln = clean[:re.search(r"X-Forwarded-For", clean, re.I).start()].count("\n") + 1
        findings.append({"rule_id": "VARNISH-POISON-002", "severity": "MEDIUM", "line": ln,
                         "message": "X-Forwarded-For trusts client header by appending instead of overwriting with client.ip."})

    for m in re.finditer(r"unset\s+req\.http\.(Authorization|Cookie)\s*;", clean, re.I):
        ln = clean[:m.start()].count("\n") + 1
        findings.append({"rule_id": "VARNISH-CACHE-001", "severity": "HIGH", "line": ln,
                         "message": f"Stripping req.http.{m.group(1)} before cache lookup can leak authenticated responses."})

    m_del = re.search(r"\bsub\s+vcl_deliver\s*\{", clean, re.I)
    if m_del:
        del_body = _extract_brace_block(clean, m_del.end() - 1)
        if not (re.search(r"unset\s+resp\.http\.X-Varnish", del_body, re.I) and re.search(r"unset\s+resp\.http\.Via", del_body, re.I)):
            ln = clean[:m_del.start()].count("\n") + 1
            findings.append({"rule_id": "VARNISH-INFO-001", "severity": "LOW", "line": ln,
                             "message": "vcl_deliver should unset both resp.http.X-Varnish and resp.http.Via."})
    return findings


def main(argv=None) -> int:
    return cli_main("varnish-vcl-security-auditor", audit_varnish_vcl, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
