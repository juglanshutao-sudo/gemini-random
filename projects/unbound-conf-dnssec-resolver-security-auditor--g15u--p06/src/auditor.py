#!/usr/bin/env python3
"""Static security auditor for Unbound unbound.conf (DNSSEC, open resolver, DoT, remote-control)."""

import re
from pathlib import Path
from typing import Dict, List


SEV_ORDER = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"INFO": "note", "LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}


def strip_inline_comment(line: str, markers=("#",)) -> str:
    in_single = False
    in_double = False
    for i, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif not in_single and not in_double:
            for m in markers:
                if line.startswith(m, i):
                    if m == "#" and i > 0 and not line[i - 1].isspace():
                        continue
                    return line[:i].strip()
    return line.strip()

def to_sarif(tool_name: str, file_path: str, findings):
    rules = {}
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "shortDescription": {"text": f["message"]},
                "defaultConfiguration": {"level": SARIF_LEVEL.get(f["severity"], "warning")},
            }
        results.append({
            "ruleId": rid,
            "level": SARIF_LEVEL.get(f["severity"], "warning"),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": file_path},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "rules": list(rules.values())}},
            "results": results,
        }],
    }


def cli_main(tool_name: str, audit_fn):
    import argparse, json, sys
    ap = argparse.ArgumentParser(description=tool_name)
    ap.add_argument("config_path", help="Path to configuration file")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    ap.add_argument("--fail-on", choices=["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default="HIGH")
    args = ap.parse_args()
    p = Path(args.config_path)
    if not p.is_file():
        print(f"Error: file not found: {args.config_path}", file=sys.stderr)
        sys.exit(2)
    text = p.read_text(encoding="utf-8", errors="replace")
    findings = audit_fn(text)
    if args.format == "json":
        print(json.dumps({"tool": tool_name, "file": args.config_path, "findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, args.config_path, findings), indent=2))
    else:
        if not findings:
            print(f"[{tool_name}] PASS: 0 security findings in {args.config_path}")
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")
    if args.fail_on != "NONE":
        thresh = SEV_ORDER[args.fail_on]
        if any(SEV_ORDER.get(f["severity"], 0) >= thresh for f in findings):
            sys.exit(1)
    sys.exit(0)



def audit_unbound_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    section = ""
    server_kv = {}
    remote_ctrl = {}
    forward_tls_blocks: List[Dict] = []
    cur_fwd = None

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = strip_inline_comment(raw, ("#",))
        if not line:
            continue
        m_sec = re.match(r"^([a-zA-Z0-9_-]+):\s*$", line)
        if m_sec:
            section = m_sec.group(1).lower()
            if section == "forward-zone":
                cur_fwd = {"line": lineno, "tls": False, "has_sni": False}
                forward_tls_blocks.append(cur_fwd)
            else:
                cur_fwd = None
            continue

        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        key = k.strip().lower()
        val = v.strip().strip('"').strip("'")
        vlow = val.lower()

        if section == "server":
            server_kv[key] = (lineno, val)
            if key == "access-control":
                parts = vlow.split()
                if len(parts) >= 2 and parts[0] in ("0.0.0.0/0", "::0/0", "::/0") and parts[1] in ("allow", "allow_snoop", "allow_setrd"):
                    findings.append({"rule_id": "UNBOUND-ACL-001", "severity": "CRITICAL", "line": lineno,
                                     "message": f"Open DNS resolver exposed globally via access-control: {val} (amplification DDoS risk)."})
            elif key == "module-config" and "validator" not in vlow:
                findings.append({"rule_id": "UNBOUND-DNSSEC-001", "severity": "HIGH", "line": lineno,
                                 "message": f"DNSSEC validator disabled in module-config: {val}."})
            elif key == "val-permissive-mode" and vlow in ("yes", "true", "1"):
                findings.append({"rule_id": "UNBOUND-DNSSEC-002", "severity": "HIGH", "line": lineno,
                                 "message": "val-permissive-mode: yes logs DNSSEC failures without rejecting bogus answers."})
            elif key == "qname-minimisation" and vlow in ("no", "false", "0"):
                findings.append({"rule_id": "UNBOUND-PRIV-001", "severity": "MEDIUM", "line": lineno,
                                 "message": "qname-minimisation: no leaks full query names to root/TLD servers."})
            elif key in ("hide-identity", "hide-version") and vlow in ("no", "false", "0"):
                findings.append({"rule_id": "UNBOUND-INFO-001", "severity": "LOW", "line": lineno,
                                 "message": f"{key}: no discloses server version/identity via CHAOS TXT queries."})
            elif key == "use-caps-for-id" and vlow in ("no", "false", "0"):
                findings.append({"rule_id": "UNBOUND-SPOOF-001", "severity": "LOW", "line": lineno,
                                 "message": "use-caps-for-id: no disables 0x20-bit DNS cache-poisoning entropy."})
            elif key == "interface" and vlow in ("0.0.0.0", "::0", "::"):
                server_kv["_wildcard_iface"] = (lineno, val)

        elif section == "remote-control":
            remote_ctrl[key] = (lineno, val)

        elif section == "forward-zone" and cur_fwd is not None:
            if key == "forward-tls-upstream" and vlow in ("yes", "true", "1"):
                cur_fwd["tls"] = True
            elif key == "forward-addr" and "#" in val:
                cur_fwd["has_sni"] = True

    if any(b["tls"] for b in forward_tls_blocks) and "tls-cert-bundle" not in server_kv and "tls-system-cert" not in server_kv:
        findings.append({"rule_id": "UNBOUND-TLS-001", "severity": "HIGH", "line": forward_tls_blocks[0]["line"],
                         "message": "forward-tls-upstream enabled without server tls-cert-bundle or tls-system-cert: yes."})
    for b in forward_tls_blocks:
        if b["tls"] and not b["has_sni"]:
            findings.append({"rule_id": "UNBOUND-TLS-002", "severity": "MEDIUM", "line": b["line"],
                             "message": "forward-tls-upstream enabled without #hostname SNI authentication on forward-addr."})

    if remote_ctrl.get("control-enable", (0, "no"))[1].lower() in ("yes", "true", "1"):
        ctrl_if = remote_ctrl.get("control-interface", (0, "127.0.0.1"))[1]
        use_cert = remote_ctrl.get("control-use-cert", (0, "yes"))[1].lower()
        if ctrl_if in ("0.0.0.0", "::0", "::"):
            findings.append({"rule_id": "UNBOUND-CTRL-001", "severity": "CRITICAL", "line": remote_ctrl["control-interface"][0],
                             "message": f"remote-control exposed on wildcard interface {ctrl_if}."})
        if use_cert in ("no", "false", "0"):
            findings.append({"rule_id": "UNBOUND-CTRL-002", "severity": "HIGH", "line": remote_ctrl["control-use-cert"][0],
                             "message": "control-use-cert: no disables TLS authentication on unbound-control."})

    return findings


if __name__ == "__main__":
    cli_main("unbound-conf-security-auditor", audit_unbound_conf)
