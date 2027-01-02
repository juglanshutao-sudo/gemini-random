#!/usr/bin/env python3
"""Squid squid.conf Proxy SSRF & ACL Security Auditor CLI (V2)."""
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Set, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    file: str
    line: int
    directive: str
    remediation: str


SENSITIVE_PORTS = {22, 23, 25, 2375, 3306, 5432, 6379, 9200, 11211, 27017}


def _expand_ports(tokens: List[str]) -> Tuple[Set[int], int]:
    ports: Set[int] = set()
    max_span = 0
    for t in tokens:
        if "-" in t:
            a_s, b_s = t.split("-", 1)
            if a_s.isdigit() and b_s.isdigit():
                a, b = int(a_s), int(b_s)
                max_span = max(max_span, b - a)
                for p in SENSITIVE_PORTS:
                    if a <= p <= b:
                        ports.add(p)
        elif t.isdigit() and int(t) in SENSITIVE_PORTS:
            ports.add(int(t))
    return ports, max_span


def audit_squid_conf(text: str, filename: str = "squid.conf") -> List[Finding]:
    findings: List[Finding] = []
    acls: Dict[str, List[Tuple[int, str, List[str]]]] = {}
    http_access: List[Tuple[int, str, List[str]]] = []

    for idx, raw in enumerate(text.splitlines(), start=1):
        s = raw.split("#", 1)[0].strip()
        if not s:
            continue
        parts = s.split()
        cmd = parts[0].lower()
        if cmd == "acl" and len(parts) >= 4:
            acls.setdefault(parts[1], []).append((idx, parts[2].lower(), parts[3:]))
        elif cmd == "http_access" and len(parts) >= 3:
            http_access.append((idx, parts[1].lower(), parts[2:]))
        elif cmd == "sslproxy_cert_error" and len(parts) >= 3 and parts[1].lower() == "allow" and parts[2].lower() == "all":
            findings.append(Finding("SQD-006", "HIGH", "TLS certificate validation bypassed (sslproxy_cert_error allow all)",
                                    filename, idx, s, "Remove 'sslproxy_cert_error allow all'."))
        elif cmd == "forwarded_for" and len(parts) >= 2 and parts[1].lower() == "on":
            findings.append(Finding("SQD-007", "LOW", "Client IP leaked via X-Forwarded-For (forwarded_for on)",
                                    filename, idx, s, "Set 'forwarded_for delete' or 'forwarded_for off'."))
        elif cmd == "httpd_suppress_version_string" and len(parts) >= 2 and parts[1].lower() == "off":
            findings.append(Finding("SQD-008", "LOW", "Squid version exposed in headers/error pages",
                                    filename, idx, s, "Set 'httpd_suppress_version_string on'."))
        elif cmd in ("icp_access", "snmp_access", "htcp_access") and len(parts) >= 3 and parts[1].lower() == "allow" and parts[2].lower() == "all":
            findings.append(Finding("SQD-009", "HIGH", f"Unrestricted {cmd} allow all",
                                    filename, idx, s, f"Restrict {cmd} or set '{cmd} deny all'."))
        elif cmd == "cachemgr_passwd" and len(parts) >= 2 and parts[1].lower() == "none":
            findings.append(Finding("SQD-010", "HIGH", "Unauthenticated Squid cache manager (cachemgr_passwd none)",
                                    filename, idx, s, "Set a strong password or 'cachemgr_passwd disable all'."))

    # Identify wildcard src ACL aliases (e.g. acl src_all src 0.0.0.0/0 or all)
    wildcard_src_acls = {"all"}
    for name, defs in acls.items():
        for _ln, atype, vals in defs:
            if atype == "src" and any(v.lower() in ("all", "0.0.0.0/0", "::/0", "0.0.0.0/0.0.0.0") for v in vals):
                wildcard_src_acls.add(name)

    # Validate Safe_ports / SSL_ports definitions for overly broad ranges or sensitive ports
    for pname in ("Safe_ports", "SSL_ports"):
        if pname in acls:
            all_vals = [v for _, atype, vals in acls[pname] if atype == "port" for v in vals]
            bad_ports, max_span = _expand_ports(all_vals)
            if max_span >= 1000 or bad_ports:
                ln0 = acls[pname][0][0]
                findings.append(Finding("SQD-012", "HIGH", f"Overly permissive {pname} port range (span={max_span}, sensitive={sorted(bad_ports)})",
                                        filename, ln0, f"acl {pname} port ...", f"Restrict {pname} to explicit safe web ports (80, 443)."))

    # Validate dst ACL contents for loopback and metadata/link-local SSRF coverage
    loopback_acls: Set[str] = set()
    linklocal_acls: Set[str] = set()
    for name, defs in acls.items():
        dst_vals = [v.lower() for _, atype, vals in defs if atype == "dst" for v in vals]
        joined = " ".join(dst_vals)
        if any(tok in joined for tok in ("127.0.0.0/8", "127.0.0.1")) and ("::1" in joined or "0.0.0.0/32" in joined):
            loopback_acls.add(name)
        if "169.254.0.0/16" in joined or "169.254.169.254" in joined:
            linklocal_acls.add(name)

    # Order-aware walk of http_access rules
    first_allow_idx = None
    saw_safe_ports_before_allow = False
    saw_connect_ssl_before_allow = False
    saw_localhost_before_allow = False
    saw_linklocal_before_allow = False

    for pos, (ln, action, toks) in enumerate(http_access):
        if action == "allow":
            if first_allow_idx is None:
                first_allow_idx = pos
            if len(toks) == 1 and toks[0] in wildcard_src_acls:
                findings.append(Finding("SQD-001", "CRITICAL", f"Open proxy: http_access allow {toks[0]} (wildcard src)",
                                        filename, ln, f"http_access allow {' '.join(toks)}", "Replace wildcard allow with explicit allowlists and terminal 'http_access deny all'."))
        elif action == "deny" and first_allow_idx is None:
            if "!Safe_ports" in toks:
                saw_safe_ports_before_allow = True
            if "CONNECT" in toks and "!SSL_ports" in toks:
                saw_connect_ssl_before_allow = True
            if any(t in loopback_acls for t in toks if not t.startswith("!")):
                saw_localhost_before_allow = True
            if any(t in linklocal_acls for t in toks if not t.startswith("!")):
                saw_linklocal_before_allow = True

    terminal_deny_all = bool(http_access) and http_access[-1][1] == "deny" and http_access[-1][2] == ["all"]
    if not terminal_deny_all:
        findings.append(Finding("SQD-002", "HIGH", "Missing terminal 'http_access deny all' fail-closed rule",
                                filename, 0, "http_access", "End http_access rules with 'http_access deny all'."))
    if not saw_safe_ports_before_allow:
        findings.append(Finding("SQD-003", "HIGH", "Missing 'http_access deny !Safe_ports' BEFORE allow rules",
                                filename, 0, "http_access", "Place 'http_access deny !Safe_ports' before any http_access allow."))
    if not saw_connect_ssl_before_allow:
        findings.append(Finding("SQD-004", "HIGH", "Missing 'http_access deny CONNECT !SSL_ports' BEFORE allow rules",
                                filename, 0, "http_access", "Place 'http_access deny CONNECT !SSL_ports' before any http_access allow."))
    if not saw_localhost_before_allow:
        findings.append(Finding("SQD-005", "HIGH", "Missing loopback SSRF deny ACL (127.0.0.0/8 + ::1) before allow rules",
                                filename, 0, "http_access", "Define 'acl to_localhost dst 127.0.0.0/8 0.0.0.0/32 ::1' and deny it before allow rules."))
    if not saw_linklocal_before_allow:
        findings.append(Finding("SQD-011", "MEDIUM", "Missing cloud metadata/link-local SSRF deny ACL (169.254.0.0/16) before allow rules",
                                filename, 0, "http_access", "Define 'acl to_linklocal dst 169.254.0.0/16 fe80::/10' and deny it before allow rules."))

    return findings


def to_sarif(findings: List[Finding]) -> dict:
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": "squid-security-auditor", "version": "2.0.0"}},
            "results": [{
                "ruleId": f.rule_id,
                "level": sev_map.get(f.severity, "warning"),
                "message": {"text": f"{f.title}. {f.remediation}"},
                "locations": [{"physicalLocation": {
                    "artifactLocation": {"uri": f.file},
                    "region": {"startLine": max(1, f.line)}
                }}]
            } for f in findings]
        }]
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Audit Squid squid.conf for SSRF, open-proxy, and ACL ordering risks.")
    parser.add_argument("config", help="Path to squid.conf")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on", choices=["CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"], default="HIGH")
    args = parser.parse_args(argv)

    try:
        text = Path(args.config).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading config: {exc}", file=sys.stderr)
        return 2

    findings = audit_squid_conf(text, str(args.config))
    if args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(findings), indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.file}:{f.line}) {f.title}")
        if not findings:
            print("OK: No security findings detected.")
    order = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "NONE": 99}
    return 1 if any(order.get(f.severity, 0) >= order[args.fail_on] for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
