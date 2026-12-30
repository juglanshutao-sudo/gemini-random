#!/usr/bin/env python3
"""
Tor Relay & Client Configuration Security Auditor (torrc).
Audits torrc files for exposed SOCKS/Control ports, missing control authentication,
permissive exit policies, unsafe logging, privilege drops, and weak relay hygiene.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    directive: str
    message: str
    remediation: str


def strip_comment(raw_line: str) -> str:
    """Strip '#' comments outside single/double quotes."""
    in_single = False
    in_double = False
    escaped = False
    out = []
    for ch in raw_line:
        if escaped:
            out.append(ch)
            escaped = False
            continue
        if ch == "\\":
            out.append(ch)
            escaped = True
            continue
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


def is_non_loopback_bind(addr_spec: str) -> bool:
    """Return True if a Tor port specification binds to a non-loopback address."""
    parts = addr_spec.split()
    if not parts:
        return False
    token = unquote(parts[0])
    lower = token.lower()
    if lower in ("0", "auto") or lower.startswith("unix:"):
        return False
    if ":" not in token:
        # Bare numeric port binds to 127.0.0.1; bare non-loopback IP (e.g. 0.0.0.0) is exposed
        if token.isdigit():
            return False
        return lower not in ("127.0.0.1", "localhost", "::1") and not lower.startswith("127.")
    if token.startswith("["):
        host = token[1:].split("]")[0].lower()
    else:
        host = token.rsplit(":", 1)[0].strip().lower()
    if host in ("127.0.0.1", "localhost", "::1"):
        return False
    if host.startswith("127."):
        return False
    return True


def parse_torrc(content: str) -> List[Tuple[int, str, str]]:
    """Parse torrc lines into (line_no, directive_lower, value_str)."""
    entries: List[Tuple[int, str, str]] = []
    for idx, raw in enumerate(content.splitlines(), start=1):
        cleaned = strip_comment(raw)
        if not cleaned:
            continue
        parts = cleaned.split(None, 1)
        directive = parts[0].lower()
        value = parts[1].strip() if len(parts) > 1 else ""
        entries.append((idx, directive, value))
    return entries


def audit_torrc(content: str) -> Dict[str, object]:
    entries = parse_torrc(content)
    findings: List[Finding] = []

    by_key: Dict[str, List[Tuple[int, str]]] = {}
    for line_no, key, val in entries:
        by_key.setdefault(key, []).append((line_no, val))

    # 1. SocksPort exposed on non-loopback interface
    for line_no, val in by_key.get("socksport", []):
        if is_non_loopback_bind(val):
            findings.append(
                Finding(
                    rule_id="TOR-001",
                    severity="CRITICAL",
                    line=line_no,
                    directive="SocksPort",
                    message=f"SocksPort '{val}' listens on a non-loopback interface, exposing an open Tor proxy.",
                    remediation="Bind SocksPort strictly to 127.0.0.1:9050 (or disable with 'SocksPort 0' on pure relays).",
                )
            )

    # 2. ControlPort exposed on non-loopback or missing authentication
    ca_list = by_key.get("cookieauthentication", [])
    has_cookie_auth = bool(ca_list) and unquote(ca_list[-1][1]).lower() in ("1", "true", "yes")
    hp_list = by_key.get("hashedcontrolpassword", [])
    has_hashed_pw = bool(hp_list) and bool(unquote(hp_list[-1][1]).strip())
    for line_no, val in by_key.get("controlport", []):
        first = unquote(val.split()[0]).lower() if val else "0"
        if first == "0":
            continue
        if is_non_loopback_bind(val):
            findings.append(
                Finding(
                    rule_id="TOR-002",
                    severity="CRITICAL",
                    line=line_no,
                    directive="ControlPort",
                    message=f"ControlPort '{val}' binds to a non-loopback address, allowing remote Tor control.",
                    remediation="Restrict ControlPort to 127.0.0.1:9051 or a permissions-restricted ControlSocket.",
                )
            )
        if not (has_cookie_auth or has_hashed_pw):
            findings.append(
                Finding(
                    rule_id="TOR-003",
                    severity="CRITICAL",
                    line=line_no,
                    directive="ControlPort",
                    message="ControlPort is enabled without CookieAuthentication 1 or HashedControlPassword.",
                    remediation="Enable 'CookieAuthentication 1' and/or set a strong 'HashedControlPassword' via 'tor --hash-password'.",
                )
            )

    # 3. SafeLogging disabled
    for line_no, val in by_key.get("safelogging", []):
        if unquote(val).lower() in ("0", "false", "no"):
            findings.append(
                Finding(
                    rule_id="TOR-004",
                    severity="HIGH",
                    line=line_no,
                    directive="SafeLogging",
                    message="SafeLogging is disabled (0), leaking client/destination IP addresses into Tor logs.",
                    remediation="Set 'SafeLogging 1' (or 'SafeLogging scrub') to scrub sensitive addresses from logs.",
                )
            )

    # 4. Permissive ExitPolicy (accept *:*)
    for line_no, val in by_key.get("exitpolicy", []):
        norm = re.sub(r"\s+", " ", unquote(val).lower()).strip()
        if norm.startswith("accept *:*") or norm == "accept *":
            findings.append(
                Finding(
                    rule_id="TOR-005",
                    severity="HIGH",
                    line=line_no,
                    directive="ExitPolicy",
                    message=f"Overly permissive ExitPolicy '{val}' allows arbitrary exit traffic including abuse-prone ports.",
                    remediation="Use 'ExitRelay 0' and 'ExitPolicy reject *:*' for non-exit relays, or a strict Reduced Exit Policy.",
                )
            )

    # 5. Missing User privilege drop when running as relay (ORPort configured)
    has_orport = any(
        unquote(v.split()[0]).lower() != "0" for _, v in by_key.get("orport", []) if v
    )
    if has_orport and "user" not in by_key:
        first_or_line = by_key["orport"][0][0]
        findings.append(
            Finding(
                rule_id="TOR-006",
                severity="MEDIUM",
                line=first_or_line,
                directive="User",
                message="ORPort relay is configured without an explicit 'User' directive to drop root privileges.",
                remediation="Add 'User debian-tor' (or dedicated unprivileged tor user) to ensure privilege drop.",
            )
        )

    # 6. Sandbox disabled on Linux relays
    for line_no, val in by_key.get("sandbox", []):
        if unquote(val).lower() in ("0", "false", "no"):
            findings.append(
                Finding(
                    rule_id="TOR-007",
                    severity="MEDIUM",
                    line=line_no,
                    directive="Sandbox",
                    message="Seccomp2 Sandbox is explicitly disabled ('Sandbox 0').",
                    remediation="Enable 'Sandbox 1' on supported Linux kernels to confine syscall surface.",
                )
            )

    # 7. Weak HashedControlPassword format check
    for line_no, val in by_key.get("hashedcontrolpassword", []):
        token = unquote(val).strip()
        if not re.fullmatch(r"16:[0-9A-Fa-f]{58}", token):
            findings.append(
                Finding(
                    rule_id="TOR-008",
                    severity="HIGH",
                    line=line_no,
                    directive="HashedControlPassword",
                    message="HashedControlPassword does not match valid Tor '16:<hex>' salted S2K hash format.",
                    remediation="Regenerate using 'tor --hash-password <strong_passphrase>'.",
                )
            )

    # 8. Missing ContactInfo on public relay
    if has_orport and "contactinfo" not in by_key:
        findings.append(
            Finding(
                rule_id="TOR-009",
                severity="LOW",
                line=by_key["orport"][0][0],
                directive="ContactInfo",
                message="Public relay (ORPort active) is missing ContactInfo for security advisories and abuse coordination.",
                remediation="Specify 'ContactInfo <operator-contact>' following Tor Relay Operator Guidelines.",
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
    vulnerable_conf = """
    # Insecure Tor relay configuration
    ORPort 9001
    SocksPort 0.0.0.0:9050 # exposed!
    ControlPort 0.0.0.0:9051
    SafeLogging 0
    ExitPolicy "accept *:*"
    Sandbox 0
    """
    res_vuln = audit_torrc(vulnerable_conf)
    vuln_ids = {f["rule_id"] for f in res_vuln["findings"]}
    expected_vuln = {"TOR-001", "TOR-002", "TOR-003", "TOR-004", "TOR-005", "TOR-006", "TOR-007", "TOR-009"}
    assert expected_vuln.issubset(vuln_ids), f"Missing expected vuln rules: {expected_vuln - vuln_ids}"

    bad_hash_conf = """
    ControlPort 127.0.0.1:9051
    HashedControlPassword plaintext_secret
    """
    res_hash = audit_torrc(bad_hash_conf)
    assert any(f["rule_id"] == "TOR-008" for f in res_hash["findings"]), "TOR-008 not triggered"

    hardened_conf = """
    # Hardened Tor non-exit relay
    User debian-tor
    ORPort 9001
    SocksPort 0
    ControlPort 127.0.0.1:9051 # local only
    CookieAuthentication 1
    SafeLogging 1
    ExitRelay 0
    ExitPolicy reject *:*
    Sandbox 1
    ContactInfo security@example.org
    """
    res_hard = audit_torrc(hardened_conf)
    assert res_hard["finding_count"] == 0, f"Hardened config produced findings: {res_hard['findings']}"

    # Quoted '#' in ContactInfo must not break parsing
    quoted_hash = """
    User debian-tor
    ORPort 9001
    ContactInfo "Ops #1 <ops@example.org>"
    ExitPolicy reject *:*
    SafeLogging 1
    """
    res_q = audit_torrc(quoted_hash)
    assert res_q["finding_count"] == 0, f"Quoted hash failed: {res_q['findings']}"

    print("[PASS] torrc_auditor self-test passed (all 9 rules + hardened + quoted-comment cases verified).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Tor torrc files for security misconfigurations.")
    parser.add_argument("file", nargs="?", help="Path to torrc file")
    parser.add_argument("--json", action="store_true", help="Output report as JSON")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification tests")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.file:
        parser.error("Provide a torrc file path or pass --self-test.")

    content = Path(args.file).read_text(encoding="utf-8")
    report = audit_torrc(content)

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Audited {args.file}: {report['finding_count']} finding(s) across {report['total_directives']} directives.")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}, {f['directive']}): {f['message']}")
            print(f"    Fix: {f['remediation']}")
    return 1 if report["severity_counts"]["CRITICAL"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
