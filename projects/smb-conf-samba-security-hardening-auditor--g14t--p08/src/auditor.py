#!/usr/bin/env python3
"""Samba smb.conf security hardening auditor."""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List


SEV_ORDER = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}


def to_sarif(tool_name: str, findings: list, filepath: str) -> dict:
    rules = {}
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "shortDescription": {"text": f["message"]},
                "properties": {"severity": f["severity"]},
            }
        results.append({
            "ruleId": rid,
            "level": SARIF_LEVEL.get(f["severity"], "warning"),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": filepath},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0", "rules": list(rules.values())}},
            "results": results,
        }],
    }


def run_cli(tool_name: str, audit_fn, argv=None) -> int:
    parser = argparse.ArgumentParser(description=f"{tool_name} security configuration auditor")
    parser.add_argument("config_file", help="Path to configuration file to audit")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on", choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"], default=None)
    args = parser.parse_args(argv)
    p = Path(args.config_file)
    if not p.is_file():
        print(f"Error: file not found: {args.config_file}", file=sys.stderr)
        return 2
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
        findings = audit_fn(text)
    except Exception as exc:
        print(f"Error parsing {args.config_file}: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps({"file": str(p), "findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, findings, str(p)), indent=2))
    else:
        if not findings:
            print(f"[OK] {p}: no security issues detected.")
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")

    if args.fail_on:
        thresh = SEV_ORDER[args.fail_on]
        if any(SEV_ORDER.get(f["severity"], 0) >= thresh for f in findings):
            return 1
    return 0


def _norm_key(k: str) -> str:
    return re.sub(r"\s+", " ", k.strip().lower())


def audit_smb_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    sections: Dict[str, Dict[str, tuple]] = {}
    cur_sec = "global"
    sections[cur_sec] = {}

    for lineno, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith(";"):
            continue
        m = re.match(r"^\[([^\]]+)\]$", s)
        if m:
            cur_sec = m.group(1).strip().lower()
            sections.setdefault(cur_sec, {})
            continue
        if "=" in s:
            k, v = s.split("=", 1)
            sections[cur_sec][_norm_key(k)] = (lineno, v.strip())

    g = sections.get("global", {})

    for proto_key in ("server min protocol", "client min protocol", "min protocol"):
        if proto_key in g:
            ln, val = g[proto_key]
            if val.upper() in ("CORE", "COREPLUS", "LANMAN1", "LANMAN2", "NT1", "SMB1"):
                findings.append({"rule_id": "SMB-PROTO-001", "severity": "CRITICAL", "line": ln, "message": f"'{proto_key} = {val}' enables legacy SMBv1 (vulnerable to EternalBlue/relay attacks); require SMB2 or SMB3."})
    if not any(k in g for k in ("server min protocol", "min protocol")):
        findings.append({"rule_id": "SMB-PROTO-002", "severity": "MEDIUM", "line": 1, "message": "server min protocol not explicitly pinned to SMB2_10 or SMB3."})

    if "server signing" in g:
        ln, val = g["server signing"]
        if val.lower() in ("disabled", "no", "off"):
            findings.append({"rule_id": "SMB-SIGN-001", "severity": "HIGH", "line": ln, "message": "server signing is disabled, exposing clients to SMB relay and MitM tampering."})
    else:
        findings.append({"rule_id": "SMB-SIGN-002", "severity": "MEDIUM", "line": 1, "message": "server signing not set to 'mandatory'; enforce signing against relay attacks."})

    if "smb encrypt" in g and g["smb encrypt"][1].lower() in ("off", "disabled", "no"):
        findings.append({"rule_id": "SMB-ENC-001", "severity": "HIGH", "line": g["smb encrypt"][0], "message": "smb encrypt explicitly disabled; set 'smb encrypt = required' or 'desired'."})

    if "ntlm auth" in g and g["ntlm auth"][1].lower() in ("yes", "true", "ntlmv1-permitted"):
        findings.append({"rule_id": "SMB-AUTH-001", "severity": "HIGH", "line": g["ntlm auth"][0], "message": f"ntlm auth = {g['ntlm auth'][1]} permits weak NTLMv1 authentication; use ntlmv2-only or disabled."})

    if "map to guest" in g and g["map to guest"][1].lower() in ("bad user", "bad password"):
        findings.append({"rule_id": "SMB-GUEST-001", "severity": "MEDIUM", "line": g["map to guest"][0], "message": f"map to guest = {g['map to guest'][1]} maps unknown logins to guest account."})

    for sec, opts in sections.items():
        if sec == "global":
            continue
        guest_ok = ("guest ok" in opts and opts["guest ok"][1].lower() in ("yes", "true")) or ("public" in opts and opts["public"][1].lower() in ("yes", "true"))
        writable = ("writable" in opts and opts["writable"][1].lower() in ("yes", "true")) or ("writeable" in opts and opts["writeable"][1].lower() in ("yes", "true")) or ("read only" in opts and opts["read only"][1].lower() in ("no", "false"))
        if guest_ok and writable:
            ln = opts.get("guest ok", opts.get("public"))[0]
            findings.append({"rule_id": "SMB-SHARE-001", "severity": "CRITICAL", "line": ln, "message": f"Share '[{sec}]' is both guest-accessible and writable."})
        elif guest_ok:
            ln = opts.get("guest ok", opts.get("public"))[0]
            findings.append({"rule_id": "SMB-SHARE-002", "severity": "HIGH", "line": ln, "message": f"Share '[{sec}]' allows unauthenticated guest access."})

        wide = "wide links" in opts and opts["wide links"][1].lower() in ("yes", "true")
        if wide:
            findings.append({"rule_id": "SMB-LINK-001", "severity": "HIGH", "line": opts["wide links"][0], "message": f"Share '[{sec}]' enables wide links, risking symlink escape outside share root."})

    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("smb-conf-auditor", audit_smb_conf))
