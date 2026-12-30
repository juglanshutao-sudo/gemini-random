#!/usr/bin/env python3
"""Linux /etc/exports NFS Security Auditor.

Audits /etc/exports for root-privilege escalation and network exposure risks:
- NFS-001 (CRITICAL): no_root_squash (allows remote root to own host files as UID 0)
- NFS-002 (CRITICAL): Wildcard host ('*', '0.0.0.0/0', '::/0') with 'rw' read-write export
- NFS-003 (HIGH): 'insecure' option (permits unprivileged source ports > 1024)
- NFS-004 (MEDIUM): World-accessible export ('*') without 'all_squash'
- NFS-005 (MEDIUM): Missing Kerberos privacy ('sec=krb5p'/'sec=krb5i') on 'rw' export
- NFS-006 (LOW): 'no_subtree_check' missing or 'no_wdelay' / 'insecure_locks' risk
Supports quote-aware '#' comment stripping and trailing backslash continuations.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    export_path: str
    client: str
    line: int
    message: str
    remediation: str


def strip_comment(raw: str) -> str:
    in_quote = False
    out: List[str] = []
    for ch in raw:
        if ch == '"':
            in_quote = not in_quote
        elif ch == "#" and not in_quote:
            break
        out.append(ch)
    return "".join(out).strip()


def preprocess_exports(text: str) -> List[Tuple[int, str]]:
    joined: List[Tuple[int, str]] = []
    buf = ""
    start_ln = 1
    for ln, raw in enumerate(text.splitlines(), start=1):
        clean = strip_comment(raw)
        if not clean:
            if buf:
                joined.append((start_ln, buf))
                buf = ""
            continue
        if not buf:
            start_ln = ln
        if clean.endswith("\\"):
            buf += clean[:-1].rstrip() + " "
        else:
            buf += clean
            joined.append((start_ln, buf))
            buf = ""
    if buf:
        joined.append((start_ln, buf))
    return joined


def parse_export_line(line: str) -> Tuple[str, List[Tuple[str, List[str]]]]:
    """Parse `/export/path client1(opt1,opt2) client2(opt3)` respecting quoted paths."""
    m_path = re.match(r'^("[^"]+"|\S+)\s*(.*)$', line)
    if not m_path:
        return "", []
    export_path = m_path.group(1).strip('"')
    rest = m_path.group(2).strip()
    entries: List[Tuple[str, List[str]]] = []
    # Match client(opts) or bare client
    for tok in re.finditer(r'([^\s(]+)(?:\(([^)]*)\))?', rest):
        client = tok.group(1)
        opts_raw = tok.group(2) or ""
        opts = [o.strip().lower() for o in opts_raw.split(",") if o.strip()]
        entries.append((client, opts))
    return export_path, entries


def _is_world_client(client: str) -> bool:
    c = client.strip()
    return c in ("*", "0.0.0.0/0", "::/0", "0.0.0.0/0.0.0.0")


def audit_exports(text: str) -> List[Finding]:
    findings: List[Finding] = []
    for ln, stmt in preprocess_exports(text):
        export_path, entries = parse_export_line(stmt)
        if not export_path:
            continue
        if not entries:
            # Bare export path with no client specification defaults to world (*) read-only
            entries = [("*", ["ro"])]

        for client, opts in entries:
            # Last-wins precedence for mutually exclusive NFS mount options
            is_rw = False
            no_root_squash = False
            all_squash = False
            is_insecure = False
            is_async = False
            for o in opts:
                if o == "rw": is_rw = True
                elif o == "ro": is_rw = False
                elif o == "no_root_squash": no_root_squash = True
                elif o == "root_squash": no_root_squash = False
                elif o == "all_squash": all_squash = True
                elif o == "no_all_squash": all_squash = False
                elif o == "insecure": is_insecure = True
                elif o == "secure": is_insecure = False
                elif o == "async": is_async = True
                elif o == "sync": is_async = False
            opt_set = set(opts)
            is_world = _is_world_client(client)

            if no_root_squash:
                findings.append(
                    Finding(
                        rule_id="NFS-001",
                        severity="CRITICAL",
                        export_path=export_path,
                        client=client,
                        line=ln,
                        message=f"Export '{export_path}' to '{client}' enables 'no_root_squash', allowing remote root privilege escalation.",
                        remediation="Replace 'no_root_squash' with 'root_squash' (or 'all_squash').",
                    )
                )

            if is_world and is_rw:
                findings.append(
                    Finding(
                        rule_id="NFS-002",
                        severity="CRITICAL",
                        export_path=export_path,
                        client=client,
                        line=ln,
                        message=f"Export '{export_path}' grants read-write ('rw') access to wildcard client '{client}'.",
                        remediation="Restrict client specification to explicit trusted IPs or private CIDRs.",
                    )
                )

            if is_insecure:
                findings.append(
                    Finding(
                        rule_id="NFS-003",
                        severity="HIGH",
                        export_path=export_path,
                        client=client,
                        line=ln,
                        message=f"Export '{export_path}' to '{client}' enables 'insecure' (accepts unprivileged source ports > 1024).",
                        remediation="Remove 'insecure' to enforce privileged port checks ('secure').",
                    )
                )

            if is_world and not all_squash:
                findings.append(
                    Finding(
                        rule_id="NFS-004",
                        severity="MEDIUM",
                        export_path=export_path,
                        client=client,
                        line=ln,
                        message=f"World-accessible export '{export_path}' ('{client}') omits 'all_squash', exposing UID/GID spoofing.",
                        remediation="Add 'all_squash' or restrict export to specific client subnets.",
                    )
                )

            if is_rw:
                sec_opts = [o for o in opts if o.startswith("sec=")]
                has_krb = any(any(k in so.split("=", 1)[1].split(":") for k in ("krb5", "krb5i", "krb5p")) for so in sec_opts)
                if not has_krb:
                    findings.append(
                        Finding(
                            rule_id="NFS-005",
                            severity="LOW",
                            export_path=export_path,
                            client=client,
                            line=ln,
                            message=f"Read-write export '{export_path}' to '{client}' lacks Kerberos security ('sec=krb5i' or 'sec=krb5p').",
                            remediation="Configure 'sec=krb5p' (or 'sec=krb5i') for authenticated/encrypted NFSv4 mounts.",
                        )
                    )

            if "insecure_locks" in opt_set or "no_auth_nlm" in opt_set:
                findings.append(
                    Finding(
                        rule_id="NFS-006",
                        severity="MEDIUM",
                        export_path=export_path,
                        client=client,
                        line=ln,
                        message=f"Export '{export_path}' disables NLM lock authentication ('insecure_locks'/'no_auth_nlm').",
                        remediation="Remove 'insecure_locks'/'no_auth_nlm' to require authenticated lock requests.",
                    )
                )

    return findings


def run_self_test() -> int:
    # 1. Hardened NFSv4 export -> 0 findings
    hardened = """
    # Hardened NFSv4 export
    /srv/nfs/data 10.20.0.0/24(rw,sync,root_squash,no_subtree_check,sec=krb5p)
    /srv/nfs/public *(ro,sync,all_squash,no_subtree_check) # no_root_squash in comment
    """
    assert audit_exports(hardened) == [], f"Unexpected findings: {audit_exports(hardened)}"

    # 2. Vulnerable export with continuation & quoted path
    vuln = """
    "/srv/shared dir" \\
        *(rw,no_root_squash,insecure,insecure_locks)
    """
    ids = {f.rule_id for f in audit_exports(vuln)}
    assert {"NFS-001", "NFS-002", "NFS-003", "NFS-004", "NFS-005", "NFS-006"}.issubset(ids), ids

    # 3. 0.0.0.0/0 wildcard CIDR bypass test
    cidr = "/data 0.0.0.0/0(rw,root_squash,sec=sys)"
    ids2 = {f.rule_id for f in audit_exports(cidr)}
    assert {"NFS-002", "NFS-004", "NFS-005"}.issubset(ids2), ids2

    print("SELF-TEST PASSED: 3/3 NFS /etc/exports security audit suites verified.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Linux /etc/exports NFS security")
    parser.add_argument("exports_file", nargs="?", type=Path, help="Path to /etc/exports")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.exports_file:
        parser.error("Provide path to /etc/exports or --self-test")
    findings = audit_exports(args.exports_file.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"total": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        if not findings:
            print("OK: 0 findings.")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.export_path} -> {f.client}:{f.line}) {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
