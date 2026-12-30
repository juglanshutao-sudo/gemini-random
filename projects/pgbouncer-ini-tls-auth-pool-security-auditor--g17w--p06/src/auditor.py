"""Offline PgBouncer pgbouncer.ini Security Auditor (V2 Red-Team Hardened)."""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

RULE_CATALOG = {
    "PGBOUNCER-AUTH-001": "Weak auth_type (trust/any/plain/md5); require scram-sha-256 or cert.",
    "PGBOUNCER-TLS-001": "Client TLS disabled or unverified on TCP listener.",
    "PGBOUNCER-TLS-002": "Server TLS disabled or unverified.",
    "PGBOUNCER-TLS-003": "Weak TLS protocol allowed (all/tlsv1.0/tlsv1.1).",
    "PGBOUNCER-NET-001": "Wildcard listen_addr (*, 0.0.0.0, ::, [::]).",
    "PGBOUNCER-ADMIN-001": "Over-privileged admin_users/stats_users (postgres/root/all/*).",
    "PGBOUNCER-DB-001": "Hardcoded plaintext password in [databases] section.",
    "PGBOUNCER-SOCK-001": "World-writable unix_socket_mode (e.g. 0777).",
}


def _strip_comment(line: str) -> str:
    in_q = None
    out = []
    for i, ch in enumerate(line):
        if ch in ('"', "'"):
            if in_q is None:
                in_q = ch
            elif in_q == ch:
                in_q = None
            out.append(ch)
        elif ch in ("#", ";") and in_q is None and (i == 0 or line[i - 1].isspace()):
            break
        else:
            out.append(ch)
    return "".join(out).strip()


def _is_wildcard_addr(tok: str) -> bool:
    t = tok.strip().strip('"\'').strip("[]")
    if t == "*":
        return True
    try:
        return ipaddress.ip_address(t).is_unspecified
    except ValueError:
        return False


def audit_pgbouncer_ini(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    section = ""
    kv: Dict[str, tuple[int, str]] = {}

    for idx, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw)
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
            continue
        if "=" not in line:
            continue
        k, v = [p.strip() for p in line.split("=", 1)]
        if section == "databases":
            if re.search(r"\bpassword\s*=\s*\S+", v, re.IGNORECASE):
                findings.append({
                    "rule_id": "PGBOUNCER-DB-001",
                    "severity": "HIGH",
                    "line": idx,
                    "message": f"Database '{k}' embeds a plaintext password in [databases]; use userlist/auth_query.",
                })
        elif section in ("pgbouncer", ""):
            kv[k.lower()] = (idx, v.strip().strip('"\''))

    ln, auth = kv.get("auth_type", (1, "md5"))
    if auth.lower() in ("trust", "any", "plain", "md5"):
        findings.append({
            "rule_id": "PGBOUNCER-AUTH-001",
            "severity": "CRITICAL" if auth.lower() in ("trust", "any") else "HIGH",
            "line": ln,
            "message": f"auth_type='{auth}' is insecure; use scram-sha-256 or cert.",
        })

    listen_ln, listen_raw = kv.get("listen_addr", (1, ""))
    has_tcp_listener = bool(listen_raw.strip())
    if has_tcp_listener:
        for tok in listen_raw.split(","):
            if _is_wildcard_addr(tok):
                findings.append({
                    "rule_id": "PGBOUNCER-NET-001",
                    "severity": "MEDIUM",
                    "line": listen_ln,
                    "message": f"listen_addr '{tok.strip()}' binds all interfaces; restrict to private IP or loopback.",
                })
                break

    if has_tcp_listener:
        ln, c_tls = kv.get("client_tls_sslmode", (1, "disable"))
        if c_tls.lower() in ("disable", "allow", "prefer"):
            findings.append({
                "rule_id": "PGBOUNCER-TLS-001",
                "severity": "HIGH",
                "line": ln,
                "message": f"client_tls_sslmode='{c_tls}' allows unencrypted client connections on TCP listener.",
            })

    ln, s_tls = kv.get("server_tls_sslmode", (1, "disable"))
    if s_tls.lower() in ("disable", "allow", "prefer"):
        findings.append({
            "rule_id": "PGBOUNCER-TLS-002",
            "severity": "HIGH",
            "line": ln,
            "message": f"server_tls_sslmode='{s_tls}' allows unencrypted or unverified backend connections.",
        })

    for pk in ("client_tls_protocols", "server_tls_protocols"):
        if pk in kv:
            pln, pv = kv[pk]
            if pv.lower() in ("all", "tlsv1.0", "tlsv1.1", "legacy"):
                findings.append({
                    "rule_id": "PGBOUNCER-TLS-003",
                    "severity": "HIGH",
                    "line": pln,
                    "message": f"{pk}='{pv}' permits deprecated TLS < 1.2.",
                })

    for ak in ("admin_users", "stats_users"):
        if ak in kv:
            aln, av = kv[ak]
            users = [u.strip().strip('"\'').lower() for u in av.split(",") if u.strip()]
            bad = [u for u in users if u in ("root", "postgres", "all", "*")]
            if bad:
                findings.append({
                    "rule_id": "PGBOUNCER-ADMIN-001",
                    "severity": "HIGH",
                    "line": aln,
                    "message": f"{ak} includes privileged/wildcard account(s): {', '.join(bad)}.",
                })

    if "unix_socket_mode" in kv:
        sln, sv = kv["unix_socket_mode"]
        if sv.endswith("7") or sv in ("0777", "777"):
            findings.append({
                "rule_id": "PGBOUNCER-SOCK-001",
                "severity": "HIGH",
                "line": sln,
                "message": f"unix_socket_mode='{sv}' is world-writable; use 0770 or 0700.",
            })

    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="PgBouncer pgbouncer.ini Security Auditor (V2)")
    ap.add_argument("config", type=Path)
    ap.add_argument("--format", choices=["json", "text"], default="json")
    args = ap.parse_args()
    findings = audit_pgbouncer_ini(args.config.read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] L{f['line']} {f['rule_id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)


if __name__ == "__main__":
    main()
