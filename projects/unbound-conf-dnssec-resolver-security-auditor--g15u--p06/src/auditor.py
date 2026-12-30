"""Unbound unbound.conf DNSSEC & Resolver Security Auditor V2."""
from __future__ import annotations
import ipaddress
import re
import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List

SEV_ORDER = {"NONE": 0, "INFO": 1, "LOW": 2, "MEDIUM": 3, "HIGH": 4, "CRITICAL": 5}
SARIF_LEVEL = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note", "INFO": "note"}
SARIF_SEC_SCORE = {"CRITICAL": "9.0", "HIGH": "7.5", "MEDIUM": "5.0", "LOW": "3.0", "INFO": "1.0"}


def strip_inline_comment(line: str, markers=("#",), preserve_hash_after_nonspace: bool = False) -> str:
    in_single = False
    in_double = False
    escaped = False
    for i, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and (in_single or in_double):
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif not in_single and not in_double:
            for m in markers:
                if line.startswith(m, i):
                    if m == "#" and preserve_hash_after_nonspace and i > 0 and not line[i - 1].isspace():
                        continue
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
    "UNBOUND-ACL-001": "Open recursive resolver allows global Internet queries.",
    "UNBOUND-ACL-002": "Wildcard listening interface without restrictive access-control.",
    "UNBOUND-DNSSEC-001": "DNSSEC validation is disabled or permissive.",
    "UNBOUND-PRIV-001": "Unbound version/identity disclosure enabled.",
    "UNBOUND-PRIV-002": "QNAME minimization disabled.",
    "UNBOUND-TLS-001": "DNS-over-TLS forwarding enabled without CA trust store.",
    "UNBOUND-TLS-002": "DNS-over-TLS forward-addr missing #hostname SNI verification.",
    "UNBOUND-CTRL-001": "Remote control interface exposed on wildcard address.",
    "UNBOUND-CTRL-002": "Remote control enabled without TLS certificates.",
}


def _is_global_cidr(net_str: str) -> bool:
    try:
        net = ipaddress.ip_network(net_str, strict=False)
        return net.prefixlen == 0
    except ValueError:
        return False


def audit_unbound_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    section = ""
    server_kv = {}
    has_restrictive_acl = False
    wildcard_iface_line = None
    allowed_v4_halves = set()
    allowed_v6_halves = set()
    forward_zones = []
    cur_fz = None
    rc_kv = {}

    for lineno, raw in enumerate(text.splitlines(), start=1):
        # Preserve '#' after non-space ONLY on forward-addr lines (for ip@port#sni)
        is_fwd_addr = bool(re.match(r"^\s*forward-addr\s*:", raw, re.I))
        line = strip_inline_comment(raw, ("#",), preserve_hash_after_nonspace=is_fwd_addr)
        if not line:
            continue
        if line.endswith(":") and " " not in line:
            section = line[:-1].strip().lower()
            if section == "forward-zone":
                cur_fz = {"line": lineno, "tls": False, "addrs": []}
                forward_zones.append(cur_fz)
            continue
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip().lower()
        val = val.strip().strip('"').strip("'")
        vlow = val.lower()

        if section == "server":
            if key == "access-control":
                parts = vlow.split()
                if len(parts) >= 2:
                    net_s, action = parts[0], parts[1]
                    if action in ("allow", "allow_snoop", "allow_setrd"):
                        if _is_global_cidr(net_s):
                            findings.append({"rule_id": "UNBOUND-ACL-001", "severity": "CRITICAL", "line": lineno,
                                             "message": f"Open recursive resolver via access-control: {val}."})
                        elif net_s in ("0.0.0.0/1", "128.0.0.0/1"):
                            allowed_v4_halves.add((net_s, lineno))
                        elif net_s in ("::/1", "8000::/1"):
                            allowed_v6_halves.add((net_s, lineno))
                        else:
                            has_restrictive_acl = True
                    elif action in ("refuse", "deny"):
                        has_restrictive_acl = True
            elif key == "val-permissive-mode" and vlow in ("yes", "true", "1"):
                findings.append({"rule_id": "UNBOUND-DNSSEC-001", "severity": "HIGH", "line": lineno,
                                 "message": "val-permissive-mode: yes disables strict DNSSEC rejection."})
            elif key == "module-config" and "validator" not in vlow:
                findings.append({"rule_id": "UNBOUND-DNSSEC-001", "severity": "HIGH", "line": lineno,
                                 "message": f"module-config ({val}) omits DNSSEC 'validator' module."})
            elif key in ("hide-version", "hide-identity") and vlow in ("no", "false", "0"):
                findings.append({"rule_id": "UNBOUND-PRIV-001", "severity": "LOW", "line": lineno,
                                 "message": f"{key}: no discloses Unbound server metadata."})
            elif key == "qname-minimisation" and vlow in ("no", "false", "0"):
                findings.append({"rule_id": "UNBOUND-PRIV-002", "severity": "MEDIUM", "line": lineno,
                                 "message": "qname-minimisation: no leaks full query names upstream."})
            elif key == "interface":
                ip_part = vlow.split("@", 1)[0]
                if ip_part in ("0.0.0.0", "::0", "::"):
                    wildcard_iface_line = lineno
            server_kv[key] = (vlow, lineno)
        elif section == "forward-zone" and cur_fz is not None:
            if key == "forward-tls-upstream" and vlow in ("yes", "true", "1"):
                cur_fz["tls"] = True
                cur_fz["tls_line"] = lineno
            elif key == "forward-addr":
                cur_fz["addrs"].append((val, lineno))
        elif section == "remote-control":
            rc_kv[key] = (vlow, lineno)

    # Split-CIDR global open resolver detection
    if {n for n, _ in allowed_v4_halves} == {"0.0.0.0/1", "128.0.0.0/1"}:
        ln = min(l for _, l in allowed_v4_halves)
        findings.append({"rule_id": "UNBOUND-ACL-001", "severity": "CRITICAL", "line": ln,
                         "message": "Split-CIDR open IPv4 resolver (0.0.0.0/1 + 128.0.0.0/1 allow)."})
    if {n for n, _ in allowed_v6_halves} == {"::/1", "8000::/1"}:
        ln = min(l for _, l in allowed_v6_halves)
        findings.append({"rule_id": "UNBOUND-ACL-001", "severity": "CRITICAL", "line": ln,
                         "message": "Split-CIDR open IPv6 resolver (::/1 + 8000::/1 allow)."})

    if wildcard_iface_line is not None and not has_restrictive_acl:
        findings.append({"rule_id": "UNBOUND-ACL-002", "severity": "HIGH", "line": wildcard_iface_line,
                         "message": "Wildcard interface configured without restrictive access-control ACL."})

    # Forward-TLS checks
    tls_zones = [b for b in forward_zones if b["tls"]]
    if tls_zones:
        sys_cert_on = server_kv.get("tls-system-cert", ("no", 1))[0] in ("yes", "true", "1")
        bundle_set = bool(server_kv.get("tls-cert-bundle", ("", 1))[0])
        if not sys_cert_on and not bundle_set:
            findings.append({"rule_id": "UNBOUND-TLS-001", "severity": "HIGH", "line": tls_zones[0].get("tls_line", tls_zones[0]["line"]),
                             "message": "forward-tls-upstream enabled without active tls-system-cert: yes or tls-cert-bundle."})
        for b in tls_zones:
            for addr_val, aln in b["addrs"]:
                if "#" not in addr_val or not addr_val.split("#", 1)[1].strip():
                    findings.append({"rule_id": "UNBOUND-TLS-002", "severity": "HIGH", "line": aln,
                                     "message": f"forward-addr '{addr_val}' under forward-tls-upstream lacks #hostname SNI."})

    # Remote-control checks (handle @port suffix)
    if rc_kv.get("control-enable", ("no", 1))[0] in ("yes", "true", "1"):
        ctrl_if, ln = rc_kv.get("control-interface", ("127.0.0.1", 1))
        ip_part = ctrl_if.split("@", 1)[0]
        try:
            if ipaddress.ip_address(ip_part).is_unspecified:
                findings.append({"rule_id": "UNBOUND-CTRL-001", "severity": "CRITICAL", "line": ln,
                                 "message": f"remote-control exposed on wildcard control-interface ({ctrl_if})."})
        except ValueError:
            pass
        if rc_kv.get("control-use-cert", ("yes", 1))[0] in ("no", "false", "0"):
            findings.append({"rule_id": "UNBOUND-CTRL-002", "severity": "HIGH", "line": rc_kv["control-use-cert"][1],
                             "message": "remote-control enabled with control-use-cert: no (unauthenticated control channel)."})

    return findings


def main(argv=None) -> int:
    return cli_main("unbound-conf-security-auditor", audit_unbound_conf, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
