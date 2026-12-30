"""HashiCorp Consul HCL/JSON ACL, Gossip Encryption & TLS Security Auditor (V2)."""
from __future__ import annotations
import argparse
import base64
import json
import re
import sys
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
    "CONSUL-ACL-001": "Consul ACL system disabled or default_policy not set to deny.",
    "CONSUL-GOSSIP-001": "Consul gossip encryption key missing or invalid (<32 decoded bytes).",
    "CONSUL-TLS-001": "TLS verify_incoming/verify_outgoing/verify_server_hostname disabled or weak tls_min_version.",
    "CONSUL-TLS-002": "Consul HTTP API exposed on wildcard address without HTTPS enforcement.",
    "CONSUL-EXEC-001": "Dangerous script checks enabled (enable_script_checks / enable_local_script_checks).",
    "CONSUL-PARSE-001": "Configuration failed JSON and HCL parsing.",
}


def _is_true(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val != 0
    if isinstance(val, str):
        return val.strip().lower() in ("true", "yes", "on", "1")
    return False


def _is_wildcard_addr(addr_str: Any) -> bool:
    if not isinstance(addr_str, str):
        return False
    for tok in addr_str.split():
        cleaned = tok.strip().strip("[]")
        if cleaned in ("0.0.0.0", "::", "::0"):
            return True
    return False


def _find_line(text: str, *needles: str) -> int:
    for idx, line in enumerate(text.splitlines(), start=1):
        low = line.lower()
        if any(n.lower() in low for n in needles):
            return idx
    return 1


def _parse_simple_hcl(text: str) -> Dict[str, Any]:
    """Lightweight recursive-descent HCL subset parser for Consul agent configs."""
    cleaned = []
    for raw in text.splitlines():
        s = strip_inline_comment(raw, ("#", "//"))
        if s:
            cleaned.append(s)
    src = "\n".join(cleaned)
    tokens = re.findall(r'"[^"]*"|\{|\}|=|\[|\]|,|[^\s\{\}=\[\],]+', src)
    pos = 0

    def parse_val():
        nonlocal pos
        if pos >= len(tokens):
            return None
        tok = tokens[pos]
        if tok == "{":
            pos += 1
            return parse_block()
        if tok == "[":
            pos += 1
            arr = []
            while pos < len(tokens) and tokens[pos] != "]":
                if tokens[pos] == ",":
                    pos += 1
                    continue
                arr.append(parse_val())
            if pos < len(tokens) and tokens[pos] == "]":
                pos += 1
            return arr
        pos += 1
        if tok.startswith('"') and tok.endswith('"'):
            return tok[1:-1]
        low = tok.lower()
        if low == "true":
            return True
        if low == "false":
            return False
        if low == "null":
            return None
        try:
            return int(tok)
        except ValueError:
            return tok

    def parse_block() -> Dict[str, Any]:
        nonlocal pos
        obj: Dict[str, Any] = {}
        while pos < len(tokens) and tokens[pos] != "}":
            if tokens[pos] == ",":
                pos += 1
                continue
            key = tokens[pos].strip('"')
            pos += 1
            if pos < len(tokens) and tokens[pos] == "=":
                pos += 1
                obj[key] = parse_val()
            elif pos < len(tokens) and tokens[pos] == "{":
                pos += 1
                obj[key] = parse_block()
            elif pos + 1 < len(tokens) and tokens[pos + 1] == "{":
                subkey = tokens[pos].strip('"')
                pos += 2
                obj.setdefault(key, {})[subkey] = parse_block()
            else:
                break
        if pos < len(tokens) and tokens[pos] == "}":
            pos += 1
        return obj

    res = parse_block()
    if not res:
        raise ValueError("Empty or invalid HCL")
    return res


def _valid_gossip_key(key: Any) -> bool:
    if not isinstance(key, str) or not key.strip():
        return False
    try:
        raw = base64.b64decode(key.strip(), validate=True)
        return len(raw) in (16, 24, 32)
    except Exception:
        return False


def audit_consul_config(text: str) -> List[Dict]:
    findings: List[Dict] = []
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        try:
            data = _parse_simple_hcl(text)
        except Exception as exc:
            return [{"rule_id": "CONSUL-PARSE-001", "severity": "HIGH", "line": 1, "message": f"Invalid JSON/HCL: {exc}"}]

    if not isinstance(data, dict):
        return [{"rule_id": "CONSUL-PARSE-001", "severity": "HIGH", "line": 1, "message": "Top-level config must be an object."}]

    acl = data.get("acl") if isinstance(data.get("acl"), dict) else {}
    if not _is_true(acl.get("enabled", False)):
        findings.append({"rule_id": "CONSUL-ACL-001", "severity": "CRITICAL", "line": _find_line(text, "acl"),
                         "message": "Consul ACL system is not enabled (acl.enabled must be true)."})
    elif str(acl.get("default_policy", "allow")).lower() != "deny":
        findings.append({"rule_id": "CONSUL-ACL-001", "severity": "CRITICAL", "line": _find_line(text, "default_policy", "acl"),
                         "message": "Consul acl.default_policy must be 'deny' (fail-closed)."})

    if not _valid_gossip_key(data.get("encrypt")):
        findings.append({"rule_id": "CONSUL-GOSSIP-001", "severity": "HIGH", "line": _find_line(text, "encrypt"),
                         "message": "Missing or invalid gossip encryption key (must be valid 16/24/32-byte base64)."})

    tls = data.get("tls") if isinstance(data.get("tls"), dict) else {}
    defaults_tls = tls.get("defaults") if isinstance(tls.get("defaults"), dict) else {}
    rpc_tls = tls.get("internal_rpc") if isinstance(tls.get("internal_rpc"), dict) else {}
    https_tls = tls.get("https") if isinstance(tls.get("https"), dict) else {}

    def eff_tls(k: str, legacy_k: str | None = None) -> bool:
        if k in rpc_tls:
            return _is_true(rpc_tls[k])
        if k in defaults_tls:
            return _is_true(defaults_tls[k])
        if legacy_k and legacy_k in data:
            return _is_true(data[legacy_k])
        return _is_true(data.get(k, False))

    if not (eff_tls("verify_incoming", "verify_incoming_rpc") and eff_tls("verify_outgoing") and eff_tls("verify_server_hostname")):
        findings.append({"rule_id": "CONSUL-TLS-001", "severity": "HIGH", "line": _find_line(text, "verify_incoming", "tls"),
                         "message": "TLS mutual auth incomplete: require verify_incoming, verify_outgoing, and verify_server_hostname."})

    for scope_name, scope_obj in [("defaults", defaults_tls), ("internal_rpc", rpc_tls), ("https", https_tls)]:
        min_v = str(scope_obj.get("tls_min_version", "")).upper()
        if min_v in ("TLSV1_0", "TLSV1_1", "TLS10", "TLS11"):
            findings.append({"rule_id": "CONSUL-TLS-001", "severity": "HIGH", "line": _find_line(text, "tls_min_version"),
                             "message": f"Weak tls_min_version={min_v} in tls.{scope_name}; require TLSv1_2 or TLSv1_3."})

    ports = data.get("ports") if isinstance(data.get("ports"), dict) else {}
    addrs = data.get("addresses") if isinstance(data.get("addresses"), dict) else {}
    http_port = ports.get("http", 8500)
    https_port = ports.get("https", -1)
    exposed = _is_wildcard_addr(data.get("client_addr", "")) or _is_wildcard_addr(addrs.get("http", ""))
    if exposed and http_port != -1 and (not isinstance(https_port, int) or https_port <= 0):
        findings.append({"rule_id": "CONSUL-TLS-002", "severity": "HIGH", "line": _find_line(text, "client_addr", "addresses"),
                         "message": "HTTP API exposed on wildcard address without HTTPS enforcement (set ports.http = -1)."})

    if _is_true(data.get("enable_script_checks", False)) or _is_true(data.get("enable_local_script_checks", False)):
        findings.append({"rule_id": "CONSUL-EXEC-001", "severity": "HIGH", "line": _find_line(text, "enable_local_script_checks", "enable_script_checks"),
                         "message": "Script checks enabled (RCE risk); disable enable_script_checks and enable_local_script_checks."})
    return findings


def main(argv=None) -> int:
    return cli_main("consul-acl-tls-security-auditor", audit_consul_config, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
