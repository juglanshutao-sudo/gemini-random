"""Lighttpd lighttpd.conf TLS, Directory Listing, CGI, WebDAV & Security Headers Auditor (V2)."""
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
    "LIGHTTPD-DIR-001": "Directory listing enabled (dir-listing.activate = enable).",
    "LIGHTTPD-TLS-001": "Weak TLS protocol (SSLv2/SSLv3/TLSv1.0/TLSv1.1) enabled via MinProtocol or Protocol.",
    "LIGHTTPD-TLS-002": "Weak OpenSSL cipher suite or @SECLEVEL=0 permitted in ssl.cipher-list / CipherString.",
    "LIGHTTPD-INFO-001": "server.tag not hardened (discloses Lighttpd banner/version).",
    "LIGHTTPD-CGI-001": "Unrestricted mod_cgi or mod_webdav enabled.",
    "LIGHTTPD-HDR-001": "Missing or invalid Strict-Transport-Security (max-age>0) or X-Content-Type-Options (nosniff).",
}


def audit_lighttpd_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    # Strip comments while preserving line numbers
    clean_lines = [strip_inline_comment(raw, ("#",)) for raw in text.splitlines()]
    full_text = "\n".join(clean_lines)
    low_full = full_text.lower()

    def line_of(pos: int) -> int:
        return full_text[:pos].count("\n") + 1

    # Directory listing (= or :=)
    for m in re.finditer(r'\b(?:dir-listing\.activate|server\.dir-listing)\s*:?=\s*"?enable"?', low_full):
        findings.append({"rule_id": "LIGHTTPD-DIR-001", "severity": "HIGH", "line": line_of(m.start()),
                         "message": "Directory listing is enabled; set dir-listing.activate = \"disable\"."})

    # Weak TLS protocols (MinProtocol, ssl.use-sslv2/3, or Protocol => "-ALL, +TLSv1.0")
    for m in re.finditer(r'ssl\.use-sslv[23]\s*:?=\s*"?enable"?|"minprotocol"\s*=>\s*"?(sslv2|sslv3|tlsv1(?:\.0)?|tlsv1\.1)(?![.\d])"?', low_full):
        findings.append({"rule_id": "LIGHTTPD-TLS-001", "severity": "HIGH", "line": line_of(m.start()),
                         "message": f"Weak TLS protocol configured: {m.group(0)}."})
    for m in re.finditer(r'"protocol"\s*=>\s*"([^"]+)"', low_full):
        if re.search(r"\+\s*(sslv2|sslv3|tlsv1(?:\.0)?|tlsv1\.1)(?![.\d])", m.group(1)):
            findings.append({"rule_id": "LIGHTTPD-TLS-001", "severity": "HIGH", "line": line_of(m.start()),
                             "message": f"Weak TLS protocol enabled in Protocol directive: {m.group(1)}."})

    # Multi-line aware CipherString / ssl.cipher-list
    for m in re.finditer(r'(?:ssl\.cipher-list\s*:?=|"cipherstring"\s*=>)\s*"([^"]+)"', full_text, re.I | re.S):
        cval = m.group(1)
        tokens = [t.strip() for t in re.split(r"[:+,\s]+", cval) if t.strip()]
        weak = [
            t for t in tokens
            if not t.startswith("!") and not t.startswith("-")
            and re.search(r"^(ALL|NULL|aNULL|eNULL|RC4|DES|3DES|MD5|EXPORT|LOW|MEDIUM|ADH|DSS|PSK|@SECLEVEL=0|.*-SHA)$", t, re.I)
        ]
        if weak:
            findings.append({"rule_id": "LIGHTTPD-TLS-002", "severity": "HIGH", "line": line_of(m.start()),
                             "message": f"Weak TLS cipher tokens: {', '.join(weak)}."})

    # server.tag
    m_tag = re.search(r'\bserver\.tag\s*:?=\s*"([^"]*)"', low_full)
    if not m_tag:
        findings.append({"rule_id": "LIGHTTPD-INFO-001", "severity": "LOW", "line": 1,
                         "message": "server.tag omitted (defaults to disclosing Lighttpd version)."})
    elif "lighttpd" in m_tag.group(1):
        findings.append({"rule_id": "LIGHTTPD-INFO-001", "severity": "LOW", "line": line_of(m_tag.start()),
                         "message": "server.tag discloses Lighttpd product/version banner."})

    # CGI / WebDAV
    for m in re.finditer(r'"mod_cgi"|webdav\.activate\s*:?=\s*"?enable"?', low_full):
        findings.append({"rule_id": "LIGHTTPD-CGI-001", "severity": "MEDIUM", "line": line_of(m.start()),
                         "message": f"High-risk handler enabled ({m.group(0)}); prefer scoped FastCGI and disable WebDAV."})

    # Validate HSTS max-age > 0 and X-Content-Type-Options == nosniff inside add-response-header
    has_valid_hsts = False
    has_valid_xcto = False
    for m in re.finditer(r'setenv\.add-response-header\s*(?:\+|:)?=\s*\((.*?)\)', low_full, re.S):
        blk = m.group(1)
        m_h = re.search(r'"strict-transport-security"\s*=>\s*"[^"]*max-age=(\d+)', blk)
        if m_h and int(m_h.group(1)) > 0:
            has_valid_hsts = True
        if re.search(r'"x-content-type-options"\s*=>\s*"nosniff"', blk):
            has_valid_xcto = True
    if not (has_valid_hsts and has_valid_xcto):
        findings.append({"rule_id": "LIGHTTPD-HDR-001", "severity": "MEDIUM", "line": 1,
                         "message": "Missing valid Strict-Transport-Security (max-age>0) and/or X-Content-Type-Options (nosniff) in setenv.add-response-header."})
    return findings


def main(argv=None) -> int:
    return cli_main("lighttpd-conf-security-auditor", audit_lighttpd_conf, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
