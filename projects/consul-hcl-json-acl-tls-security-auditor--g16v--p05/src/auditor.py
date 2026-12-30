"""HashiCorp Consul Agent Config (JSON) ACL, Gossip & TLS Security Auditor."""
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
    "CONSUL-PARSE-001": "Invalid JSON configuration syntax.",
    "CONSUL-ACL-001": "Consul ACL system is disabled (acl.enabled != true).",
    "CONSUL-ACL-002": "Consul ACL default_policy is 'allow' instead of 'deny'.",
    "CONSUL-GOSSIP-001": "Consul gossip encryption key ('encrypt') is missing or empty.",
    "CONSUL-TLS-001": "TLS verify_incoming / verify_outgoing / verify_server_hostname not enforced.",
    "CONSUL-TLS-002": "Plaintext HTTP API port exposed alongside wildcard client_addr.",
    "CONSUL-RCE-001": "Remote script checks enabled (enable_script_checks / enable_local_script_checks).",
}


def _find_line(text: str, key: str) -> int:
    m = re.search(rf'"{re.escape(key)}"\s*:', text)
    return text.count("\n", 0, m.start()) + 1 if m else 1


def audit_consul_config(text: str) -> List[Dict]:
    findings: List[Dict] = []
    try:
        cfg = json.loads(text)
    except Exception as e:
        return [{"rule_id": "CONSUL-PARSE-001", "severity": "HIGH", "line": 1, "message": f"Invalid JSON: {e}"}]
    if not isinstance(cfg, dict):
        return [{"rule_id": "CONSUL-PARSE-001", "severity": "HIGH", "line": 1, "message": "Root config must be a JSON object."}]

    acl = cfg.get("acl")
    if not isinstance(acl, dict) or not acl.get("enabled", False):
        findings.append({"rule_id": "CONSUL-ACL-001", "severity": "CRITICAL", "line": _find_line(text, "acl"),
                         "message": "Consul ACLs are disabled; set acl.enabled = true."})
    elif str(acl.get("default_policy", "allow")).lower() != "deny":
        findings.append({"rule_id": "CONSUL-ACL-002", "severity": "CRITICAL", "line": _find_line(text, "default_policy"),
                         "message": f"acl.default_policy is '{acl.get('default_policy', 'allow')}'; enforce 'deny'."})

    if not str(cfg.get("encrypt", "") or "").strip():
        findings.append({"rule_id": "CONSUL-GOSSIP-001", "severity": "HIGH", "line": _find_line(text, "encrypt"),
                         "message": "Gossip encryption key ('encrypt') is not configured."})

    # TLS checks (top-level legacy or modern tls.defaults)
    tls_def = cfg.get("tls", {}).get("defaults", {}) if isinstance(cfg.get("tls"), dict) else {}
    v_in = bool(cfg.get("verify_incoming") or cfg.get("verify_incoming_rpc") or tls_def.get("verify_incoming"))
    v_out = bool(cfg.get("verify_outgoing") or tls_def.get("verify_outgoing"))
    v_host = bool(cfg.get("verify_server_hostname") or (cfg.get("tls", {}).get("internal_rpc", {}).get("verify_server_hostname") if isinstance(cfg.get("tls"), dict) else False))
    if not (v_in and v_out and v_host):
        findings.append({"rule_id": "CONSUL-TLS-001", "severity": "HIGH", "line": _find_line(text, "tls"),
                         "message": "Incomplete mTLS enforcement: require verify_incoming, verify_outgoing, and verify_server_hostname."})

    client_addr = str(cfg.get("client_addr", "127.0.0.1") or "").strip()
    ports = cfg.get("ports", {}) if isinstance(cfg.get("ports"), dict) else {}
    http_port = ports.get("http", 8500)
    if client_addr in ("0.0.0.0", "::", "::0") and http_port != -1:
        findings.append({"rule_id": "CONSUL-TLS-002", "severity": "CRITICAL", "line": _find_line(text, "client_addr"),
                         "message": f"Plaintext HTTP API (port {http_port}) bound to wildcard client_addr '{client_addr}'; set ports.http = -1."})

    if cfg.get("enable_script_checks", False) or cfg.get("enable_local_script_checks", False):
        findings.append({"rule_id": "CONSUL-RCE-001", "severity": "CRITICAL", "line": _find_line(text, "enable_script_checks"),
                         "message": "Script health checks enabled (RCE vector if agent HTTP API is reachable)."})

    return findings


def main(argv=None) -> int:
    return cli_main("consul-config-security-auditor", audit_consul_config, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
