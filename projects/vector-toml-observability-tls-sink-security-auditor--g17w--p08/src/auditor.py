"""Datadog Vector vector.toml API Exposure, Sink TLS & Secret Hygiene Security Auditor."""
from __future__ import annotations
import argparse
import json
import sys
import tomllib
from pathlib import Path
from typing import Any, Dict, List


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
    "VECTOR-API-001": "Vector GraphQL API enabled on wildcard 0.0.0.0 or with playground exposed.",
    "VECTOR-TLS-001": "TLS certificate or hostname verification disabled (verify_certificate/verify_hostname=false).",
    "VECTOR-SINK-001": "Network sink configured with plaintext http:// endpoint.",
    "VECTOR-CRED-001": "Hardcoded API key/token/password in vector.toml instead of ${{ENV_VAR}}.",
    "VECTOR-PARSE-001": "Invalid TOML syntax.",
}


def _find_line(text: str, needle: str) -> int:
    for i, line in enumerate(text.splitlines(), start=1):
        if needle.lower() in line.lower():
            return i
    return 1


def _walk_dict(obj: Any, path: str, out: List[tuple[str, Dict[str, Any]]]):
    if isinstance(obj, dict):
        out.append((path, obj))
        for k, v in obj.items():
            _walk_dict(v, f"{path}.{k}" if path else k, out)


def audit_vector_toml(text: str) -> List[Dict]:
    findings: List[Dict] = []
    try:
        data = tomllib.loads(text)
    except Exception as exc:
        return [{"rule_id": "VECTOR-PARSE-001", "severity": "HIGH", "line": 1, "message": f"Invalid TOML: {exc}"}]

    api = data.get("api") if isinstance(data.get("api"), dict) else {}
    if api.get("enabled") is True:
        addr = str(api.get("address", "127.0.0.1:8686"))
        if addr.startswith("0.0.0.0:") or addr.startswith("[::]:"):
            findings.append({"rule_id": "VECTOR-API-001", "severity": "HIGH", "line": _find_line(text, "address"),
                             "message": f"Vector API exposed on wildcard address '{addr}'."})
        if api.get("playground") is True:
            findings.append({"rule_id": "VECTOR-API-001", "severity": "MEDIUM", "line": _find_line(text, "playground"),
                             "message": "Vector GraphQL API playground enabled."})

    nodes: List[tuple[str, Dict[str, Any]]] = []
    _walk_dict(data, "", nodes)
    for pth, d in nodes:
        if d.get("verify_certificate") is False:
            findings.append({"rule_id": "VECTOR-TLS-001", "severity": "CRITICAL", "line": _find_line(text, "verify_certificate"),
                             "message": f"TLS verify_certificate=false at {pth}."})
        if d.get("verify_hostname") is False:
            findings.append({"rule_id": "VECTOR-TLS-001", "severity": "HIGH", "line": _find_line(text, "verify_hostname"),
                             "message": f"TLS verify_hostname=false at {pth}."})
        for url_k in ("uri", "endpoint", "endpoints"):
            if url_k in d and pth.startswith("sinks."):
                vals = d[url_k] if isinstance(d[url_k], list) else [d[url_k]]
                for u in vals:
                    if isinstance(u, str) and u.lower().startswith("http://") and not any(h in u.lower() for h in ("127.0.0.1", "localhost")):
                        findings.append({"rule_id": "VECTOR-SINK-001", "severity": "HIGH", "line": _find_line(text, u),
                                         "message": f"Plaintext HTTP sink endpoint '{u}' at {pth}."})
        for ck in ("api_key", "token", "password", "default_api_key"):
            if ck in d and isinstance(d[ck], str) and d[ck] and not d[ck].startswith("${"):
                findings.append({"rule_id": "VECTOR-CRED-001", "severity": "HIGH", "line": _find_line(text, ck),
                                 "message": f"Hardcoded secret '{ck}' at {pth}; use ${{ENV_VAR}}."})
    return findings


def main(argv=None) -> int:
    return cli_main("vector-toml-security-auditor", audit_vector_toml, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
