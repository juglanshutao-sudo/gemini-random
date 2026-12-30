"""Suricata suricata.yaml IDS/IPS Capture, Privilege & Evasion Auditor (V2)."""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List
import yaml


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
    "SURICATA-NET-001": "HOME_NET set to 'any' or wildcard /0 (blinds directional IDS signatures).",
    "SURICATA-PRIV-001": "Suricata run-as non-root user/group missing or set to root/UID 0.",
    "SURICATA-BYPASS-001": "Stream checksum-validation disabled, async-oneside enabled, or exception-policy ignore.",
    "SURICATA-PARSER-001": "Critical app-layer protocol parser (tls/http/http2/dns/quic/ssh/smb) disabled.",
    "SURICATA-LOG-001": "EVE JSON alert logging disabled, missing alert type, or routed to /dev/null.",
    "SURICATA-PARSE-001": "YAML parsing error.",
}


def _is_false_like(val: Any) -> bool:
    if isinstance(val, bool):
        return not val
    if isinstance(val, (int, float)):
        return val == 0
    if isinstance(val, str):
        return val.strip().lower() in ("no", "false", "off", "0", "disable", "disabled")
    return False


def _is_true_like(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val != 0
    if isinstance(val, str):
        return val.strip().lower() in ("yes", "true", "on", "1", "enable", "enabled")
    return False


def _find_line(text: str, *needles: str) -> int:
    for idx, line in enumerate(text.splitlines(), start=1):
        low = line.lower()
        if any(n.lower() in low for n in needles):
            return idx
    return 1


def _home_net_is_wildcard(val: Any) -> bool:
    if isinstance(val, list):
        return any(_home_net_is_wildcard(x) for x in val)
    s = re.sub(r"[\s\[\]]+", "", str(val or "")).lower()
    if not s:
        return True
    parts = [p for p in s.split(",") if p]
    return any(p in ("any", "0.0.0.0/0", "::/0") for p in parts)


def audit_suricata_yaml(text: str) -> List[Dict]:
    findings: List[Dict] = []
    try:
        data = yaml.safe_load(text) or {}
    except Exception as exc:
        return [{"rule_id": "SURICATA-PARSE-001", "severity": "HIGH", "line": 1, "message": f"Invalid YAML: {exc}"}]
    if not isinstance(data, dict):
        return [{"rule_id": "SURICATA-PARSE-001", "severity": "HIGH", "line": 1, "message": "Root YAML must be a mapping."}]

    vars_sec = data.get("vars") if isinstance(data.get("vars"), dict) else {}
    addr_groups = vars_sec.get("address-groups") if isinstance(vars_sec.get("address-groups"), dict) else {}
    if _home_net_is_wildcard(addr_groups.get("HOME_NET")):
        findings.append({"rule_id": "SURICATA-NET-001", "severity": "HIGH", "line": _find_line(text, "HOME_NET"),
                         "message": "HOME_NET is set to 'any' or wildcard /0; restrict to monitored internal CIDRs."})

    run_as = data.get("run-as") if isinstance(data.get("run-as"), dict) else {}
    r_user = str(run_as.get("user", "")).strip().lower()
    r_group = str(run_as.get("group", "")).strip().lower()
    if not r_user or r_user in ("root", "0") or r_group in ("root", "0"):
        findings.append({"rule_id": "SURICATA-PRIV-001", "severity": "HIGH", "line": _find_line(text, "run-as"),
                         "message": "Suricata run-as must specify a non-root user and non-root group."})

    stream = data.get("stream") if isinstance(data.get("stream"), dict) else {}
    if _is_false_like(stream.get("checksum-validation", True)):
        findings.append({"rule_id": "SURICATA-BYPASS-001", "severity": "MEDIUM", "line": _find_line(text, "checksum-validation"),
                         "message": "stream.checksum-validation is disabled (IDS evasion risk if NIC offload is absent)."})
    if _is_true_like(stream.get("async-oneside", False)):
        findings.append({"rule_id": "SURICATA-BYPASS-001", "severity": "HIGH", "line": _find_line(text, "async-oneside"),
                         "message": "stream.async-oneside enabled (weakens TCP state tracking against evasion)."})
    if str(data.get("exception-policy", "")).strip().lower() == "ignore":
        findings.append({"rule_id": "SURICATA-BYPASS-001", "severity": "HIGH", "line": _find_line(text, "exception-policy"),
                         "message": "exception-policy: ignore fails open under memcap exhaustion."})

    app_layer = data.get("app-layer") if isinstance(data.get("app-layer"), dict) else {}
    protos = app_layer.get("protocols") if isinstance(app_layer.get("protocols"), dict) else {}
    for proto in ("tls", "http", "http2", "dns", "quic", "ssh", "smb"):
        if proto not in protos:
            continue
        p_cfg = protos[proto]
        if (isinstance(p_cfg, dict) and _is_false_like(p_cfg.get("enabled", True))) or (not isinstance(p_cfg, dict) and _is_false_like(p_cfg)):
            findings.append({"rule_id": "SURICATA-PARSER-001", "severity": "HIGH", "line": _find_line(text, f"{proto}:"),
                             "message": f"Critical app-layer protocol parser '{proto}' is disabled."})

    outputs = data.get("outputs") if isinstance(data.get("outputs"), list) else []
    eve_ok = False
    for item in outputs:
        if isinstance(item, dict) and "eve-log" in item and isinstance(item["eve-log"], dict):
            ev = item["eve-log"]
            fname = str(ev.get("filename", "eve.json")).strip()
            types = ev.get("types")
            has_alert = True if types is None else any(
                (t == "alert") or (isinstance(t, dict) and "alert" in t) for t in (types if isinstance(types, list) else [])
            )
            if _is_true_like(ev.get("enabled", False)) and fname != "/dev/null" and has_alert:
                eve_ok = True
    if not eve_ok:
        findings.append({"rule_id": "SURICATA-LOG-001", "severity": "MEDIUM", "line": _find_line(text, "eve-log"),
                         "message": "EVE JSON alert logging is disabled, lacks 'alert' in types, or writes to /dev/null."})
    return findings


def main(argv=None) -> int:
    return cli_main("suricata-yaml-security-auditor", audit_suricata_yaml, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
