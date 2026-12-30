"""OpenLDAP slapd.conf TLS, SSF, Anonymous Bind & RootPW Security Auditor."""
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
    "LDAP-AUTH-001": "Plaintext rootpw or weak hash ({CRYPT}/{MD5}/{SHA}) configured.",
    "LDAP-TLS-001": "Missing TLS enforcement (security tls=1 / ssf) or weak TLSProtocolMin.",
    "LDAP-ANON-001": "Anonymous bind not disallowed (missing disallow bind_anon).",
    "LDAP-ACL-001": "Overly permissive wildcard ACL (access to * by * read/write).",
}


def audit_slapd_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    has_disallow_anon = False
    has_tls_sec = False

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = strip_inline_comment(raw, ("#",))
        if not line:
            continue
        low = line.lower()
        toks = line.split()
        cmd = toks[0].lower()

        if cmd == "rootpw" and len(toks) >= 2:
            val = toks[1]
            if not val.startswith("{") or any(val.upper().startswith(w) for w in ("{CLEARTEXT}", "{CRYPT}", "{MD5}", "{SHA}")):
                findings.append({"rule_id": "LDAP-AUTH-001", "severity": "CRITICAL", "line": lineno,
                                 "message": "Plaintext or weak rootpw hash; use {SSHA} or {ARGON2}."})
        elif cmd == "disallow" and "bind_anon" in low:
            has_disallow_anon = True
        elif cmd == "security":
            if re.search(r"\btls\s*=\s*[1-9]|\bssf\s*=\s*(128|256)", low):
                has_tls_sec = True
        elif cmd == "tlsprotocolmin" and len(toks) >= 2:
            if toks[1] in ("3.0", "3.1", "3.2"):
                findings.append({"rule_id": "LDAP-TLS-001", "severity": "HIGH", "line": lineno,
                                 "message": f"Weak TLSProtocolMin {toks[1]} (allows SSLv3/TLSv1.0/1.1); require >= 3.3 (TLS 1.2)."})
        elif cmd == "access":
            if re.search(r"\bby\s+\*\s+(read|write|manage)\b", low) or re.search(r"\bby\s+anonymous\s+(read|write)\b", low):
                findings.append({"rule_id": "LDAP-ACL-001", "severity": "HIGH", "line": lineno,
                                 "message": f"Overly permissive ACL grants anonymous/world access: {line}"})

    if not has_disallow_anon:
        findings.append({"rule_id": "LDAP-ANON-001", "severity": "MEDIUM", "line": 1,
                         "message": "Missing 'disallow bind_anon' directive."})
    if not has_tls_sec:
        findings.append({"rule_id": "LDAP-TLS-001", "severity": "HIGH", "line": 1,
                         "message": "Missing 'security tls=1' or 'security ssf=128' transport encryption requirement."})
    return findings


def main(argv=None) -> int:
    return cli_main("openldap-slapd-security-auditor", audit_slapd_conf, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
