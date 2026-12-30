"""Varnish Cache VCL (default.vcl) Cache Poisoning & ACL Security Auditor."""
from __future__ import annotations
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
    "VARNISH-ACL-001": "PURGE/BAN method allowed without client.ip ACL restriction.",
    "VARNISH-POISON-001": "Unkeyed X-Forwarded-Host / X-Original-URL forwarded without stripping or hashing.",
    "VARNISH-POISON-002": "X-Forwarded-For appended/trusted blindly without stripping client-supplied header.",
    "VARNISH-CACHE-001": "Authenticated requests (Authorization/Cookie) cached without pass.",
    "VARNISH-INFO-001": "Varnish version/cache metadata headers (X-Varnish/Via/Server) not stripped in vcl_deliver.",
}


def _strip_vcl_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    return "\n".join(strip_inline_comment(line, ("#", "//")) for line in text.splitlines())


def audit_varnish_vcl(text: str) -> List[Dict]:
    findings: List[Dict] = []
    cleaned = _strip_vcl_comments(text)

    def line_of(pos: int) -> int:
        return cleaned.count("\n", 0, pos) + 1

    # 1. PURGE / BAN without ACL check
    for m in re.finditer(r'req\.method\s*==\s*"(PURGE|BAN)"', cleaned, re.I):
        window = cleaned[m.start():m.start() + 300]
        if not re.search(r"client\.ip\s*!?~\s*[a-zA-Z_][a-zA-Z0-9_]*", window):
            findings.append({"rule_id": "VARNISH-ACL-001", "severity": "CRITICAL", "line": line_of(m.start()),
                             "message": f"HTTP {m.group(1)} handler lacks client.ip ~ <acl> restriction (unauthenticated cache purge)."})

    # 2. Unstripped X-Forwarded-Host / X-Original-URL cache poisoning risk
    if re.search(r"req\.http\.(X-Forwarded-Host|X-Original-URL|X-Rewrite-URL)", cleaned, re.I):
        if not re.search(r"unset\s+req\.http\.(X-Forwarded-Host|X-Original-URL|X-Rewrite-URL)", cleaned, re.I):
            m = re.search(r"req\.http\.(X-Forwarded-Host|X-Original-URL|X-Rewrite-URL)", cleaned, re.I)
            findings.append({"rule_id": "VARNISH-POISON-001", "severity": "HIGH", "line": line_of(m.start()),
                             "message": f"Header {m.group(1)} referenced without unset; risk of web cache poisoning."})

    # 3. Blind X-Forwarded-For trust
    m_xff = re.search(r"set\s+req\.http\.X-Forwarded-For\s*=\s*req\.http\.X-Forwarded-For\s*\+", cleaned, re.I)
    if m_xff:
        findings.append({"rule_id": "VARNISH-POISON-002", "severity": "MEDIUM", "line": line_of(m_xff.start()),
                         "message": "Appending to client-supplied X-Forwarded-For allows IP spoofing unless edge-stripped."})

    # 4. Caching authenticated requests (return(hash) when Authorization or Cookie present)
    m_auth = re.search(r"unset\s+req\.http\.Authorization\s*;", cleaned, re.I)
    if m_auth:
        findings.append({"rule_id": "VARNISH-CACHE-001", "severity": "HIGH", "line": line_of(m_auth.start()),
                         "message": "Unsetting req.http.Authorization may cause private authenticated responses to be cached."})

    # 5. Missing header stripping in vcl_deliver
    m_del = re.search(r"sub\s+vcl_deliver\s*\{([^}]*)\}", cleaned, re.I | re.S)
    if not m_del or not re.search(r"unset\s+resp\.http\.(X-Varnish|Via|Server)", m_del.group(1), re.I):
        ln = line_of(m_del.start()) if m_del else 1
        findings.append({"rule_id": "VARNISH-INFO-001", "severity": "LOW", "line": ln,
                         "message": "vcl_deliver does not unset X-Varnish/Via/Server response headers."})

    return findings


def main(argv=None) -> int:
    return cli_main("varnish-vcl-security-auditor", audit_varnish_vcl, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
