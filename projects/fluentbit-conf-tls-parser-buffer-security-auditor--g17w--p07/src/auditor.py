"""Fluent Bit fluent-bit.conf HTTP Server, TLS Verification & Buffer Limit Security Auditor."""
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
    "FLUENTBIT-HTTP-001": "Built-in HTTP monitoring/API server exposed on 0.0.0.0 (CVE-2024-4323 attack surface).",
    "FLUENTBIT-TLS-001": "Output plugin has TLS disabled or tls.verify Off (MITM risk).",
    "FLUENTBIT-BUF-001": "Input plugin missing Mem_Buf_Limit (unbounded memory DoS risk).",
    "FLUENTBIT-CRED-001": "Hardcoded HTTP_Passwd / API key in plaintext configuration.",
}


def audit_fluentbit_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    sections: List[tuple[str, int, Dict[str, tuple[str, int]]]] = []
    cur_sec, cur_ln, cur_kv = None, 1, {}

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = strip_inline_comment(raw, ("#",))
        if not line:
            continue
        m_sec = re.match(r"^\[([A-Za-z0-9_]+)\]$", line)
        if m_sec:
            if cur_sec is not None:
                sections.append((cur_sec, cur_ln, cur_kv))
            cur_sec = m_sec.group(1).upper()
            cur_ln = lineno
            cur_kv = {}
            continue
        parts = line.split(None, 1)
        if len(parts) == 2 and cur_sec is not None:
            cur_kv[parts[0].lower()] = (parts[1].strip(), lineno)
    if cur_sec is not None:
        sections.append((cur_sec, cur_ln, cur_kv))

    for sec, sec_ln, kv in sections:
        if sec == "SERVICE":
            http_srv = kv.get("http_server", ("off", sec_ln))[0].lower()
            http_listen, ln_hl = kv.get("http_listen", ("0.0.0.0", sec_ln))
            if http_srv in ("on", "true", "1") and http_listen in ("0.0.0.0", "::"):
                findings.append({"rule_id": "FLUENTBIT-HTTP-001", "severity": "CRITICAL", "line": ln_hl,
                                 "message": "HTTP_Server On bound to wildcard 0.0.0.0 (restrict to 127.0.0.1)."})
        elif sec == "INPUT":
            if "mem_buf_limit" not in kv and "storage.type" not in kv:
                findings.append({"rule_id": "FLUENTBIT-BUF-001", "severity": "MEDIUM", "line": sec_ln,
                                 "message": "INPUT plugin lacks Mem_Buf_Limit or filesystem storage.type backpressure cap."})
        elif sec == "OUTPUT":
            name = kv.get("name", ("", sec_ln))[0].lower()
            if name not in ("stdout", "null", "file", "exit"):
                tls_v, ln_t = kv.get("tls", ("off", sec_ln))
                verify_v, ln_v = kv.get("tls.verify", ("on", sec_ln))
                if tls_v.lower() not in ("on", "true", "1"):
                    findings.append({"rule_id": "FLUENTBIT-TLS-001", "severity": "HIGH", "line": ln_t,
                                     "message": f"Network OUTPUT '{name}' does not enable tls On."})
                elif verify_v.lower() in ("off", "false", "0"):
                    findings.append({"rule_id": "FLUENTBIT-TLS-001", "severity": "HIGH", "line": ln_v,
                                     "message": f"Network OUTPUT '{name}' disables tls.verify."})
        for cred_k in ("http_passwd", "password", "shared_key", "api_key"):
            if cred_k in kv:
                val, ln_c = kv[cred_k]
                if val and not val.startswith("${"):
                    findings.append({"rule_id": "FLUENTBIT-CRED-001", "severity": "HIGH", "line": ln_c,
                                     "message": f"Hardcoded credential in '{cred_k}'; use ${{ENV_VAR}} substitution."})
    return findings


def main(argv=None) -> int:
    return cli_main("fluentbit-conf-security-auditor", audit_fluentbit_conf, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
