#!/usr/bin/env python3
"""PgBouncer (pgbouncer.ini) PostgreSQL Connection Pooler Security Auditor.

Audits [pgbouncer] section with quote-aware ';' and '#' comment stripping and
last-wins semantics for:
- PGB-001 (CRITICAL): auth_type = trust / any (unauthenticated DB access)
- PGB-002 (HIGH): auth_type = md5 / plain (weak legacy password auth vs scram-sha-256)
- PGB-003 (HIGH): client_tls_sslmode = disable / allow (unencrypted client traffic)
- PGB-004 (HIGH): server_tls_sslmode = disable / allow (unencrypted backend DB traffic)
- PGB-005 (HIGH): listen_addr = * or 0.0.0.0 / :: without require/verify-* client TLS
- PGB-006 (MEDIUM): Missing auth_file when auth_type requires credentials, or weak client_tls_protocols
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
    directive: str
    line: int
    message: str
    remediation: str


def strip_ini_comment(raw: str) -> str:
    in_single = False
    in_double = False
    out: List[str] = []
    for ch in raw:
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch in (";", "#") and not in_single and not in_double:
            break
        out.append(ch)
    return "".join(out).strip()


def parse_pgbouncer_ini(text: str) -> Dict[str, Dict[str, Tuple[str, int]]]:
    sections: Dict[str, Dict[str, Tuple[str, int]]] = {}
    cur = "<root>"
    sections[cur] = {}
    for ln, raw in enumerate(text.splitlines(), start=1):
        line = strip_ini_comment(raw)
        if not line:
            continue
        m_sec = re.match(r"^\[([^\]]+)\]$", line)
        if m_sec:
            cur = m_sec.group(1).strip().lower()
            sections.setdefault(cur, {})
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            key = k.strip().lower()
            val = v.strip().strip('"').strip("'")
            sections.setdefault(cur, {})[key] = (val, ln)
    return sections


def audit_pgbouncer(text: str) -> List[Finding]:
    findings: List[Finding] = []
    secs = parse_pgbouncer_ini(text)
    pgb = secs.get("pgbouncer", {})

    if not pgb:
        findings.append(
            Finding(
                rule_id="PGB-000",
                severity="HIGH",
                directive="[pgbouncer]",
                line=1,
                message="Missing [pgbouncer] configuration section.",
                remediation="Define a hardened [pgbouncer] section with scram-sha-256 and TLS.",
            )
        )
        return findings

    # PGB-001 & PGB-002: auth_type
    auth_val, auth_ln = pgb.get("auth_type", ("md5", 0))
    auth_low = auth_val.lower()
    if auth_low in ("trust", "any"):
        findings.append(
            Finding(
                rule_id="PGB-001",
                severity="CRITICAL",
                directive="auth_type",
                line=auth_ln,
                message=f"auth_type = '{auth_val}' disables client password authentication.",
                remediation="Set 'auth_type = scram-sha-256' (or 'cert').",
            )
        )
    elif auth_low in ("md5", "plain"):
        findings.append(
            Finding(
                rule_id="PGB-002",
                severity="HIGH",
                directive="auth_type",
                line=auth_ln,
                message=f"auth_type = '{auth_val}' uses weak legacy authentication.",
                remediation="Upgrade to 'auth_type = scram-sha-256' or 'cert'.",
            )
        )

    # PGB-003: client_tls_sslmode
    ctls_val, ctls_ln = pgb.get("client_tls_sslmode", ("disable", 0))
    ctls_low = ctls_val.lower()
    if ctls_low in ("disable", "allow", "prefer"):
        findings.append(
            Finding(
                rule_id="PGB-003",
                severity="HIGH",
                directive="client_tls_sslmode",
                line=ctls_ln,
                message=f"client_tls_sslmode = '{ctls_val}' permits plaintext client connections.",
                remediation="Set 'client_tls_sslmode = require' (or 'verify-full') with valid cert/key.",
            )
        )

    # PGB-004: server_tls_sslmode
    stls_val, stls_ln = pgb.get("server_tls_sslmode", ("disable", 0))
    stls_low = stls_val.lower()
    if stls_low in ("disable", "allow", "prefer"):
        findings.append(
            Finding(
                rule_id="PGB-004",
                severity="HIGH",
                directive="server_tls_sslmode",
                line=stls_ln,
                message=f"server_tls_sslmode = '{stls_val}' permits unencrypted connections to PostgreSQL backend.",
                remediation="Set 'server_tls_sslmode = verify-full' (or at minimum 'require').",
            )
        )

    # PGB-005: wildcard listen_addr without strict client TLS
    listen_val, listen_ln = pgb.get("listen_addr", ("", 0))
    addrs = [a.strip() for a in listen_val.split(",") if a.strip()]
    if any(a in ("*", "0.0.0.0", "::") for a in addrs) and ctls_low not in ("require", "verify-ca", "verify-full"):
        findings.append(
            Finding(
                rule_id="PGB-005",
                severity="HIGH",
                directive="listen_addr",
                line=listen_ln,
                message=f"listen_addr = '{listen_val}' exposes pooler on all interfaces without enforced client TLS.",
                remediation="Bind to private interface/127.0.0.1 or enforce client_tls_sslmode = verify-full.",
            )
        )

    # PGB-006: weak TLS protocol versions
    for proto_key in ("client_tls_protocols", "server_tls_protocols"):
        if proto_key in pgb:
            pv, pln = pgb[proto_key]
            plow = pv.lower()
            if plow in ("all", "legacy") or "tlsv1.0" in plow or "tlsv1.1" in plow or re.search(r"\btlsv1(?!\.)\b", plow):
                findings.append(
                    Finding(
                        rule_id="PGB-006",
                        severity="MEDIUM",
                        directive=proto_key,
                        line=pln,
                        message=f"{proto_key} = '{pv}' allows deprecated TLS < 1.2 protocols.",
                        remediation=f"Set '{proto_key} = secure' (TLSv1.2+).",
                    )
                )

    # PGB-008: auth_file required for password-based auth_type
    if auth_val.lower() in ("md5", "scram-sha-256", "plain") and not pgb.get("auth_file", ("", 0))[0].strip():
        findings.append(
            Finding(
                rule_id="PGB-008",
                severity="MEDIUM",
                directive="auth_file",
                line=auth_ln,
                message=f"auth_type = '{auth_val}' configured without auth_file.",
                remediation="Configure auth_file pointing to a 0600-protected userlist.txt.",
            )
        )

    return findings


def run_self_test() -> int:
    hardened = """
    [databases]
    appdb = host=10.0.0.5 port=5432 dbname=appdb

    [pgbouncer]
    listen_addr = 127.0.0.1
    listen_port = 6432
    auth_type = scram-sha-256 ; auth_type = trust in comment
    auth_file = /etc/pgbouncer/userlist.txt
    client_tls_sslmode = verify-full
    client_tls_protocols = secure
    server_tls_sslmode = verify-full
    server_tls_protocols = secure
    """
    assert audit_pgbouncer(hardened) == [], f"Unexpected findings: {audit_pgbouncer(hardened)}"

    vuln = """
    [pgbouncer]
    listen_addr = *
    auth_type = scram-sha-256
    auth_type = trust
    client_tls_sslmode = disable
    server_tls_sslmode = prefer
    client_tls_protocols = legacy
    """
    ids = {f.rule_id for f in audit_pgbouncer(vuln)}
    assert {"PGB-001", "PGB-003", "PGB-004", "PGB-005", "PGB-006"}.issubset(ids), ids

    tls12_cfg = "[pgbouncer]\nauth_type = scram-sha-256\nauth_file = /etc/pgbouncer/userlist.txt\nclient_tls_sslmode = verify-full\nserver_tls_sslmode = verify-full\nclient_tls_protocols = tlsv1.2,tlsv1.3\nserver_tls_protocols = tlsv1.3\nlisten_addr = 127.0.0.1\n"
    f_tls12 = audit_pgbouncer(tls12_cfg)
    assert not any(f.rule_id == "PGB-006" for f in f_tls12), f"False positive PGB-006 on TLS 1.2/1.3: {f_tls12}"
    print("SELF-TEST PASSED: 3/3 PgBouncer security audit suites verified (incl. TLS 1.2/1.3 non-FP).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit PgBouncer pgbouncer.ini security")
    parser.add_argument("config", nargs="?", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.config:
        parser.error("Provide path to pgbouncer.ini or --self-test")
    findings = audit_pgbouncer(args.config.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"total": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        if not findings:
            print("OK: 0 findings.")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.directive}:{f.line}) {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
