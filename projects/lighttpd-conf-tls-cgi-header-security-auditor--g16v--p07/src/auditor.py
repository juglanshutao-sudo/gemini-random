"""Lighttpd lighttpd.conf TLS, Directory Listing, CGI & Security Headers Auditor."""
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
    "LIGHTTPD-DIR-001": "Directory listing enabled (dir-listing.activate = enable).",
    "LIGHTTPD-TLS-001": "Weak TLS protocol (SSLv2/SSLv3/TLSv1/TLSv1.1) enabled.",
    "LIGHTTPD-TLS-002": "Weak OpenSSL cipher suite permitted in ssl.cipher-list / CipherString.",
    "LIGHTTPD-INFO-001": "server.tag not hardened (discloses Lighttpd version).",
    "LIGHTTPD-CGI-001": "Unrestricted mod_cgi enabled without path scoping.",
    "LIGHTTPD-HDR-001": "Missing Strict-Transport-Security or X-Content-Type-Options security headers.",
}


def audit_lighttpd_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    has_server_tag = False
    has_hsts = False
    has_xcto = False

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = strip_inline_comment(raw, ("#",))
        if not line:
            continue
        low = line.lower()

        if re.search(r'\b(dir-listing\.activate|server\.dir-listing)\s*=\s*"?enable"?', low):
            findings.append({"rule_id": "LIGHTTPD-DIR-001", "severity": "HIGH", "line": lineno,
                             "message": "Directory listing is enabled; set dir-listing.activate = \"disable\"."})
        if re.search(r'ssl\.use-sslv[23]\s*=\s*"?enable"?', low) or re.search(r'minprotocol"\s*=>\s*"?(sslv2|sslv3|tlsv1(?:\.0)?|tlsv1\.1)(?![.\d])"?', low):
            findings.append({"rule_id": "LIGHTTPD-TLS-001", "severity": "HIGH", "line": lineno,
                             "message": f"Weak TLS protocol configured: {line}."})
        if "cipher" in low and ("ssl.cipher-list" in low or "cipherstring" in low):
            m_val = re.search(r'=\s*"([^"]+)"|=>\s*"([^"]+)"', line)
            cval = (m_val.group(1) or m_val.group(2)) if m_val else line
            tokens = [t.strip() for t in re.split(r"[:+,\s]+", cval) if t.strip()]
            weak = [t for t in tokens if not t.startswith("!") and not t.startswith("-") and re.search(r"(^ALL$|NULL|aNULL|eNULL|RC4|DES|3DES|MD5|EXPORT|LOW|ADH)", t, re.I)]
            if weak:
                findings.append({"rule_id": "LIGHTTPD-TLS-002", "severity": "HIGH", "line": lineno,
                                 "message": f"Weak TLS cipher tokens: {', '.join(weak)}."})
        if re.search(r"\bserver\.tag\s*=", low):
            has_server_tag = True
            if re.search(r"lighttpd/\d", low):
                findings.append({"rule_id": "LIGHTTPD-INFO-001", "severity": "LOW", "line": lineno,
                                 "message": "server.tag explicitly discloses Lighttpd version."})
        if re.search(r'"mod_cgi"', low):
            findings.append({"rule_id": "LIGHTTPD-CGI-001", "severity": "MEDIUM", "line": lineno,
                             "message": "mod_cgi loaded globally; prefer scoped FastCGI or restrict CGI paths."})
        if "strict-transport-security" in low:
            has_hsts = True
        if "x-content-type-options" in low:
            has_xcto = True

    if not has_server_tag:
        findings.append({"rule_id": "LIGHTTPD-INFO-001", "severity": "LOW", "line": 1,
                         "message": "server.tag omitted (defaults to disclosing Lighttpd version)."})
    if not (has_hsts and has_xcto):
        findings.append({"rule_id": "LIGHTTPD-HDR-001", "severity": "MEDIUM", "line": 1,
                         "message": "Missing Strict-Transport-Security and/or X-Content-Type-Options in setenv.add-response-header."})
    return findings


def main(argv=None) -> int:
    return cli_main("lighttpd-conf-security-auditor", audit_lighttpd_conf, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
