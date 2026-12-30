"""Offline OpenLDAP slapd.conf Security Auditor (V2 Red-Team Hardened)."""
from __future__ import annotations

import argparse
import json
import re
import textwrap
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

RULE_CATALOG = {
    "LDAP-AUTH-001": "Plaintext or non-allowlisted weak rootpw hash scheme.",
    "LDAP-TLS-001": "TLSProtocolMin allows TLS < 1.2 (3.3).",
    "LDAP-TLS-002": "Missing transport confidentiality (security tls=1 or ssf>=128).",
    "LDAP-ACL-001": "Overly permissive ACL grants anonymous/wildcard read, write, or manage.",
    "LDAP-ANON-001": "Anonymous binds not explicitly disallowed via exact 'disallow bind_anon' (CVE-2026-44551).",
}

STRONG_ROOTPW_PREFIXES = ("{ARGON2}", "{SSHA}", "{SSHA256}", "{SSHA512}", "{PBKDF2", "{PBKDF2-SHA256}", "{PBKDF2-SHA512}")


def _unfold_slapd_lines(text: str) -> List[Tuple[int, str]]:
    """Unfold slapd.conf(5) whitespace-indented continuation lines into logical directives."""
    logical: List[Tuple[int, str]] = []
    for idx, raw in enumerate(textwrap.dedent(text).splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw[0].isspace() and logical:
            ln0, prev = logical[-1]
            logical[-1] = (ln0, prev + " " + raw.strip())
        else:
            logical.append((idx, raw.strip()))
    return logical


def _parse_tls_min(val: str) -> Tuple[int, int] | None:
    v = val.strip().strip('"\'').lower()
    if v in ("tlsv1.0", "tlsv1", "sslv3"):
        return (3, 1)
    if v == "tlsv1.1":
        return (3, 2)
    if v == "tlsv1.2":
        return (3, 3)
    if v == "tlsv1.3":
        return (3, 4)
    m = re.match(r"^(\d+)(?:\.(\d+))?", v)
    if m:
        return (int(m.group(1)), int(m.group(2) or 0))
    return None


def audit_slapd_conf(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    has_security_tls = False
    has_disallow_anon = False

    for ln, line in _unfold_slapd_lines(text):
        toks = line.split()
        cmd = toks[0].lower()
        rest = line[len(toks[0]) :].strip()

        if cmd == "rootpw" and len(toks) >= 2:
            pw = toks[1].strip('"\'')
            pw_u = pw.upper()
            if not any(pw_u.startswith(pref) for pref in STRONG_ROOTPW_PREFIXES):
                findings.append({
                    "rule_id": "LDAP-AUTH-001",
                    "severity": "CRITICAL",
                    "line": ln,
                    "message": "rootpw must use an allowlisted strong hash ({ARGON2}, {SSHA256}, {SSHA512}, {SSHA}, {PBKDF2*}).",
                })
        elif cmd == "disallow":
            dis_toks = [t.lower() for t in toks[1:]]
            if "bind_anon" in dis_toks:
                has_disallow_anon = True
        elif cmd == "security":
            for m in re.finditer(r"\b(ssf|tls|transport|simple_bind)=(\d+)\b", rest, re.IGNORECASE):
                k, val = m.group(1).lower(), int(m.group(2))
                if (k == "tls" and val >= 1) or (k in ("ssf", "transport", "simple_bind") and val >= 128):
                    has_security_tls = True
        elif cmd == "tlsprotocolmin" and len(toks) >= 2:
            ver = _parse_tls_min(toks[1])
            if ver is None or ver < (3, 3):
                findings.append({
                    "rule_id": "LDAP-TLS-001",
                    "severity": "HIGH",
                    "line": ln,
                    "message": f"TLSProtocolMin '{toks[1]}' permits TLS < 1.2 (3.3).",
                })
        elif cmd == "access":
            low = line.lower()
            if re.search(r"\bby\s+(\*|anonymous)\s+(read|write|manage)\b", low):
                findings.append({
                    "rule_id": "LDAP-ACL-001",
                    "severity": "HIGH",
                    "line": ln,
                    "message": "ACL grants read/write/manage access to '*' or 'anonymous'.",
                })

    if not has_security_tls:
        findings.append({
            "rule_id": "LDAP-TLS-002",
            "severity": "HIGH",
            "line": 1,
            "message": "Missing 'security tls=1' or 'security ssf=128' transport confidentiality directive.",
        })
    if not has_disallow_anon:
        findings.append({
            "rule_id": "LDAP-ANON-001",
            "severity": "HIGH",
            "line": 1,
            "message": "Missing exact 'disallow bind_anon' directive (CVE-2026-44551 empty-password bypass risk).",
        })
    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="OpenLDAP slapd.conf Security Auditor (V2)")
    ap.add_argument("config", type=Path)
    ap.add_argument("--format", choices=["json", "text"], default="json")
    args = ap.parse_args()
    findings = audit_slapd_conf(args.config.read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] L{f['line']} {f['rule_id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)


if __name__ == "__main__":
    main()
