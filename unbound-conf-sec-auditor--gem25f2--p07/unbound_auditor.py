#!/usr/bin/env python3
"""
Unbound DNS Resolver (unbound.conf) Security Auditor.
Audits Unbound configurations for open recursion (0.0.0.0/0 / ::/0 allow), identity/version leaks,
disabled QNAME minimisation, DNSSEC hardening regressions, missing trust anchor, and exposed remote-control.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    section: str
    line: int
    directive: str
    message: str
    remediation: str


def strip_comment(raw_line: str) -> str:
    in_single = False
    in_double = False
    out = []
    for ch in raw_line:
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            break
        out.append(ch)
    return "".join(out).strip()


def unquote(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    return val


def parse_unbound_conf(content: str) -> List[Tuple[str, int, str, str]]:
    """Parse unbound.conf into (section_lower, line_no, key_lower, value_str)."""
    entries: List[Tuple[str, int, str, str]] = []
    section = "root"
    for idx, raw in enumerate(content.splitlines(), start=1):
        cleaned = strip_comment(raw)
        if not cleaned:
            continue
        if cleaned.endswith(":") and cleaned[:-1].strip().lower() in ("server", "remote-control", "stub-zone", "forward-zone", "auth-zone", "view", "dnscrypt", "cachedb", "python", "rpz"):
            section = cleaned[:-1].strip().lower()
            continue
        if ":" in cleaned:
            k, v = cleaned.split(":", 1)
            entries.append((section, idx, k.strip().lower(), v.strip()))
    return entries


def audit_unbound_conf(content: str) -> Dict[str, object]:
    entries = parse_unbound_conf(content)
    findings: List[Finding] = []

    server_keys: Dict[str, List[Tuple[int, str]]] = {}
    rc_keys: Dict[str, List[Tuple[int, str]]] = {}

    for sec, ln, key, val in entries:
        if sec == "server":
            server_keys.setdefault(key, []).append((ln, val))
        elif sec == "remote-control":
            rc_keys.setdefault(key, []).append((ln, val))

    # 1. Open recursive resolver (access-control: 0.0.0.0/0 allow or ::/0 allow)
    for ln, val in server_keys.get("access-control", []):
        norm = re.sub(r"\s+", " ", unquote(val).lower()).strip()
        parts = norm.split()
        if len(parts) >= 2 and parts[0] in ("0.0.0.0/0", "::/0", "::0/0") and parts[1] in ("allow", "allow_snoop", "allow_setrd"):
            findings.append(
                Finding(
                    rule_id="UNB-001",
                    severity="CRITICAL",
                    section="server",
                    line=ln,
                    directive="access-control",
                    message=f"Open DNS recursion enabled ('access-control: {val}'), creating a DNS amplification DDoS vector.",
                    remediation="Restrict access-control to trusted local subnets (e.g., 127.0.0.0/8 allow, 10.0.0.0/8 allow) and default-refuse 0.0.0.0/0.",
                )
            )

    # 2. hide-identity disabled
    for ln, val in server_keys.get("hide-identity", []):
        if unquote(val).lower() in ("no", "false", "0"):
            findings.append(
                Finding(
                    rule_id="UNB-002",
                    severity="MEDIUM",
                    section="server",
                    line=ln,
                    directive="hide-identity",
                    message="hide-identity is disabled, disclosing server hostname via id.server/hostname.bind CHAOS queries.",
                    remediation="Set 'hide-identity: yes' in server: section.",
                )
            )

    # 3. hide-version disabled
    for ln, val in server_keys.get("hide-version", []):
        if unquote(val).lower() in ("no", "false", "0"):
            findings.append(
                Finding(
                    rule_id="UNB-003",
                    severity="MEDIUM",
                    section="server",
                    line=ln,
                    directive="hide-version",
                    message="hide-version is disabled, disclosing exact Unbound version via version.bind queries.",
                    remediation="Set 'hide-version: yes' in server: section.",
                )
            )

    # 4. qname-minimisation disabled
    for ln, val in server_keys.get("qname-minimisation", []):
        if unquote(val).lower() in ("no", "false", "0"):
            findings.append(
                Finding(
                    rule_id="UNB-004",
                    severity="HIGH",
                    section="server",
                    line=ln,
                    directive="qname-minimisation",
                    message="QNAME minimisation (RFC 9156) is disabled, leaking full query names to upstream root/TLD servers.",
                    remediation="Set 'qname-minimisation: yes' in server: section.",
                )
            )

    # 5. harden-dnssec-stripped disabled
    for ln, val in server_keys.get("harden-dnssec-stripped", []):
        if unquote(val).lower() in ("no", "false", "0"):
            findings.append(
                Finding(
                    rule_id="UNB-005",
                    severity="HIGH",
                    section="server",
                    line=ln,
                    directive="harden-dnssec-stripped",
                    message="harden-dnssec-stripped is disabled, allowing DNSSEC downgrade attacks via stripped RRSIGs.",
                    remediation="Set 'harden-dnssec-stripped: yes' in server: section.",
                )
            )

    # 6. Missing auto-trust-anchor-file in server section
    if server_keys and "auto-trust-anchor-file" not in server_keys and "trust-anchor-file" not in server_keys:
        first_ln = next(iter(server_keys.values()))[0][0]
        findings.append(
            Finding(
                rule_id="UNB-006",
                severity="HIGH",
                section="server",
                line=first_ln,
                directive="auto-trust-anchor-file",
                message="No root DNSSEC trust anchor configured (missing auto-trust-anchor-file).",
                remediation="Configure 'auto-trust-anchor-file: \"/var/lib/unbound/root.key\"' for RFC 5011 DNSSEC validation.",
            )
        )

    # 7. remote-control exposed on non-loopback
    rc_list = rc_keys.get("control-enable", [])
    rc_enabled = bool(rc_list) and unquote(rc_list[-1][1]).lower() in ("yes", "true", "1")
    if rc_enabled:
        is_unix_only = bool(rc_keys.get("control-interface")) and all(unquote(v).startswith("/") for _, v in rc_keys.get("control-interface", []))
        for ln, val in rc_keys.get("control-interface", []):
            iface = unquote(val).lower().split("@", 1)[0]
            if iface in ("0.0.0.0", "::", "::0") or (
                not iface.startswith("127.") and iface not in ("::1", "localhost") and not iface.startswith("/")
            ):
                findings.append(
                    Finding(
                        rule_id="UNB-007",
                        severity="CRITICAL",
                        section="remote-control",
                        line=ln,
                        directive="control-interface",
                        message=f"remote-control is enabled on non-loopback interface '{iface}'.",
                        remediation="Bind control-interface to 127.0.0.1, ::1, or a restricted Unix domain socket.",
                    )
                )
        for ln, val in rc_keys.get("control-use-cert", []):
            if (not is_unix_only) and unquote(val).lower() in ("no", "false", "0"):
                findings.append(
                    Finding(
                        rule_id="UNB-008",
                        severity="HIGH",
                        section="remote-control",
                        line=ln,
                        directive="control-use-cert",
                        message="remote-control TLS client/server certificate authentication is disabled.",
                        remediation="Keep 'control-use-cert: yes' unless bound strictly to a root-only Unix socket.",
                    )
                )

    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1

    return {
        "total_directives": len(entries),
        "finding_count": len(findings),
        "severity_counts": counts,
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> int:
    vulnerable = """
    server:
        interface: 0.0.0.0
        access-control: 0.0.0.0/0 allow
        hide-identity: no
        hide-version: no
        qname-minimisation: no
        harden-dnssec-stripped: no

    remote-control:
        control-enable: yes
        control-interface: 0.0.0.0
        control-use-cert: no
    """
    res_v = audit_unbound_conf(vulnerable)
    ids = {f["rule_id"] for f in res_v["findings"]}
    expected = {f"UNB-00{i}" for i in range(1, 9)}
    assert expected == ids, f"Expected {expected}, got {ids}"

    hardened = """
    server:
        interface: 127.0.0.1
        access-control: 0.0.0.0/0 refuse
        access-control: 127.0.0.0/8 allow
        hide-identity: yes
        hide-version: yes
        qname-minimisation: yes
        harden-dnssec-stripped: yes
        auto-trust-anchor-file: "/var/lib/unbound/root.key"

    remote-control:
        control-enable: yes
        control-interface: 127.0.0.1
        control-use-cert: yes
    """
    res_h = audit_unbound_conf(hardened)
    assert res_h["finding_count"] == 0, f"Hardened unbound.conf failed: {res_h['findings']}"

    print("[PASS] unbound_auditor self-test passed (all 8 rules + hardened DNSSEC config verified).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Unbound unbound.conf for DNS security misconfigurations.")
    parser.add_argument("file", nargs="?", help="Path to unbound.conf")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification tests")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.file:
        parser.error("Provide an unbound.conf path or pass --self-test.")

    report = audit_unbound_conf(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Audited {args.file}: {report['finding_count']} finding(s) across {report['total_directives']} directives.")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['section']}: line {f['line']}, {f['directive']}): {f['message']}")
            print(f"    Fix: {f['remediation']}")
    return 1 if report["severity_counts"]["CRITICAL"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
