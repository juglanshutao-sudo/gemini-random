"""Offline RabbitMQ rabbitmq.conf hardening auditor (CVE-2026-67218)."""
from __future__ import annotations
import argparse, json, re, sys
from typing import Dict, List, Optional, Tuple

def to_sarif(tool_name: str, findings: list, target: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
            "results": [{
                "ruleId": f["rule_id"],
                "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                "message": {"text": f"{f['title']} ({f['cve']}): {f['detail']} Remediation: {f['remediation']}"},
                "locations": [{"physicalLocation": {
                    "artifactLocation": {"uri": target},
                    "region": {"startLine": max(1, int(f.get("line", 1)))}
                }}]
            } for f in findings]
        }]
    }


def _parse_ver(s: str) -> Optional[Tuple[int, int, int, bool]]:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)(?:[-.](?:rc|alpha|beta)[\w.-]*)?", s, re.IGNORECASE)
    if not m:
        return None
    pre = bool(re.search(r"[-.](?:rc|alpha|beta)", m.group(0), re.IGNORECASE))
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), pre


def _is_vuln_cve_2026_67218(v: Tuple[int, int, int, bool]) -> bool:
    maj, mn, pat, pre = v
    if maj != 4:
        return maj < 4
    if mn == 0:
        return (pat < 22) or (pat == 22 and pre)
    if mn == 1:
        return (pat < 11) or (pat == 11 and pre)
    if mn == 2:
        return (pat < 6) or (pat == 6 and pre)
    return False


def audit_config(text: str) -> List[Dict]:
    findings: List[Dict] = []
    rmq_ver = None
    ver_line = 1
    stream_mgmt_enabled = False
    stream_line = 1
    guest_remote = None
    mgmt_wildcard = None
    weak_default_pass = None

    for idx, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#"):
            vm = re.search(r"rabbitmq[_\s-]?version\s*[:=]\s*([0-9]+\.[0-9]+\.[0-9]+[^\s]*)", s, re.IGNORECASE)
            if vm and not rmq_ver:
                rmq_ver, ver_line = vm.group(1), idx
            if "rabbitmq_stream_management" in s:
                stream_mgmt_enabled, stream_line = True, idx
            continue
        if "rabbitmq_stream_management" in s:
            stream_mgmt_enabled, stream_line = True, idx
        if "=" not in s:
            continue
        k, v = [x.strip() for x in s.split("=", 1)]
        kl, vl = k.lower(), v.strip().strip("'\"").lower()
        if kl == "loopback_users.guest" and vl == "false":
            guest_remote = idx
        elif kl == "management.tcp.ip" and vl in ("0.0.0.0", "::", "[::]"):
            mgmt_wildcard = idx
        elif kl == "default_pass" and (len(v.strip()) < 14 or vl in ("guest", "changeme", "password", "rabbitmq")):
            weak_default_pass = idx

    if rmq_ver:
        pv = _parse_ver(rmq_ver)
        if pv and _is_vuln_cve_2026_67218(pv) and stream_mgmt_enabled:
            findings.append({
                "rule_id": "RMQ-001", "severity": "HIGH", "cve": "CVE-2026-67218",
                "title": "RabbitMQ < 4.0.22 / 4.1.11 / 4.2.6 with rabbitmq_stream_management privilege escalation",
                "detail": f"RabbitMQ {rmq_ver} with rabbitmq_stream_management allows management-tag users to create super-streams without configure rights.",
                "remediation": "Upgrade to RabbitMQ 4.0.22+, 4.1.11+, or 4.2.6+ and disable rabbitmq_stream_management if unused.",
                "line": ver_line,
            })
    if guest_remote:
        findings.append({
            "rule_id": "RMQ-002", "severity": "CRITICAL", "cve": "CWE-798",
            "title": "Default guest user allowed from remote hosts",
            "detail": "loopback_users.guest = false permits remote login using default guest credentials.",
            "remediation": "Remove loopback_users.guest = false (keep guest loopback-only or delete guest user).",
            "line": guest_remote,
        })
    if mgmt_wildcard:
        findings.append({
            "rule_id": "RMQ-003", "severity": "HIGH", "cve": "CVE-2026-67218",
            "title": "Management HTTP API exposed on wildcard interface",
            "detail": "management.tcp.ip binds on 0.0.0.0/::, exposing HTTP management endpoints broadly.",
            "remediation": "Bind management.tcp.ip to 127.0.0.1 or a restricted admin VLAN with TLS.",
            "line": mgmt_wildcard,
        })
    if weak_default_pass:
        findings.append({
            "rule_id": "RMQ-004", "severity": "HIGH", "cve": "CWE-521",
            "title": "Weak or default RabbitMQ default_pass configured",
            "detail": "default_pass is shorter than 14 characters or uses a known default value.",
            "remediation": "Configure a strong 24+ character password and rotate default credentials.",
            "line": weak_default_pass,
        })
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="RabbitMQ rabbitmq.conf hardening auditor (CVE-2026-67218)")
    ap.add_argument("config", help="Path to rabbitmq.conf")
    ap.add_argument("--sarif", action="store_true")
    args = ap.parse_args()
    try:
        with open(args.config, "r", encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print(f"Error reading {args.config}: {e}", file=sys.stderr)
        return 1
    findings = audit_config(text)
    if args.sarif:
        print(json.dumps(to_sarif("rabbitmq-stream-mgmt-hardening-auditor", findings, args.config), indent=2))
    else:
        print(json.dumps({"target": args.config, "findings": findings}, indent=2))
    return 2 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
