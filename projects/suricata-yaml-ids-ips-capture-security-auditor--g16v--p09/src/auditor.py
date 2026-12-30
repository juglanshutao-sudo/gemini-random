"""Suricata suricata.yaml IDS/IPS Capture & Parser Security Auditor."""
from __future__ import annotations
import re
import yaml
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
    "SURICATA-PARSE-001": "Invalid YAML syntax in suricata.yaml.",
    "SURICATA-NET-001": "HOME_NET is set to 'any', disabling directional rule scoping.",
    "SURICATA-PRIV-001": "Suricata run-as user/group not configured (runs as root).",
    "SURICATA-BYPASS-001": "Stream/packet checksum-validation disabled or midstream/async-oneside bypass enabled.",
    "SURICATA-PARSER-001": "Critical app-layer protocol parser (tls/http/dns) is disabled.",
    "SURICATA-LOG-001": "eve-log JSON telemetry output is missing or disabled.",
}


def _find_line(text: str, key: str) -> int:
    m = re.search(rf"^\s*{re.escape(key)}\s*:", text, re.M)
    return text.count("\n", 0, m.start()) + 1 if m else 1


def audit_suricata_yaml(text: str) -> List[Dict]:
    findings: List[Dict] = []
    # Strip YAML %YAML directive if present so PyYAML safe_load handles Suricata headers
    cleaned_yaml = re.sub(r"^%YAML\s+[^\n]*\n", "", text, flags=re.M)
    try:
        cfg = yaml.safe_load(cleaned_yaml) or {}
    except Exception as e:
        return [{"rule_id": "SURICATA-PARSE-001", "severity": "HIGH", "line": 1, "message": f"Invalid YAML: {e}"}]
    if not isinstance(cfg, dict):
        return [{"rule_id": "SURICATA-PARSE-001", "severity": "HIGH", "line": 1, "message": "Root YAML must be a mapping."}]

    vars_blk = cfg.get("vars", {}) if isinstance(cfg.get("vars"), dict) else {}
    addr_groups = vars_blk.get("address-groups", {}) if isinstance(vars_blk.get("address-groups"), dict) else {}
    home_net = str(addr_groups.get("HOME_NET", "") or "").strip().lower()
    if not home_net or home_net in ("any", "[any]"):
        findings.append({"rule_id": "SURICATA-NET-001", "severity": "HIGH", "line": _find_line(text, "HOME_NET"),
                         "message": "HOME_NET is 'any' or unset; scope to internal CIDR ranges."})

    run_as = cfg.get("run-as")
    if not isinstance(run_as, dict) or not run_as.get("user") or str(run_as.get("user")).lower() == "root":
        findings.append({"rule_id": "SURICATA-PRIV-001", "severity": "HIGH", "line": _find_line(text, "run-as"),
                         "message": "Suricata lacks non-root run-as.user privilege drop."})

    stream = cfg.get("stream", {}) if isinstance(cfg.get("stream"), dict) else {}
    if str(stream.get("checksum-validation", "yes")).lower() in ("no", "false"):
        findings.append({"rule_id": "SURICATA-BYPASS-001", "severity": "HIGH", "line": _find_line(text, "checksum-validation"),
                         "message": "stream.checksum-validation is disabled (IDS evasion via invalid TCP checksums)."})
    if str(stream.get("midstream", "false")).lower() in ("yes", "true"):
        findings.append({"rule_id": "SURICATA-BYPASS-001", "severity": "MEDIUM", "line": _find_line(text, "midstream"),
                         "message": "stream.midstream: true weakens TCP handshake validation."})

    app_layer = cfg.get("app-layer", {}) if isinstance(cfg.get("app-layer"), dict) else {}
    protos = app_layer.get("protocols", {}) if isinstance(app_layer.get("protocols"), dict) else {}
    for proto in ("tls", "http", "dns"):
        p_cfg = protos.get(proto)
        if isinstance(p_cfg, dict) and str(p_cfg.get("enabled", "yes")).lower() in ("no", "false"):
            findings.append({"rule_id": "SURICATA-PARSER-001", "severity": "HIGH", "line": _find_line(text, proto),
                             "message": f"app-layer.protocols.{proto}.enabled is disabled (blinds protocol inspection)."})

    outputs = cfg.get("outputs", [])
    eve_enabled = False
    if isinstance(outputs, list):
        for item in outputs:
            if isinstance(item, dict) and isinstance(item.get("eve-log"), dict):
                if str(item["eve-log"].get("enabled", "no")).lower() in ("yes", "true"):
                    eve_enabled = True
    if not eve_enabled:
        findings.append({"rule_id": "SURICATA-LOG-001", "severity": "MEDIUM", "line": _find_line(text, "eve-log"),
                         "message": "outputs.eve-log is missing or disabled; JSON alert telemetry lost."})

    return findings


def main(argv=None) -> int:
    return cli_main("suricata-yaml-security-auditor", audit_suricata_yaml, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
