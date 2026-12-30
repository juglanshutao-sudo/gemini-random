#!/usr/bin/env python3
"""Zero-dependency PostgreSQL pg_hba.conf Authentication & CIDR Exposure Auditor (P06).

Audits PostgreSQL host-based authentication files against CIS PostgreSQL Benchmark:
trust/password/md5 authentication methods, wildcard CIDR exposure (0.0.0.0/0, ::/0),
unencrypted TCP host rules (prefer hostssl), remote superuser access, quoted tokens,
split IP+netmask syntax, include/include_dir directives, and semantic first-match-wins shadowing.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import shlex
from pathlib import Path

VALID_TYPES = {"local", "host", "hostssl", "hostnossl", "hostgssenc", "hostnogssenc"}
INCLUDE_DIRECTIVES = {"include", "include_if_exists", "include_dir"}


def _is_ip_literal(tok: str) -> bool:
    try:
        ipaddress.ip_address(tok)
        return True
    except ValueError:
        return False


def _to_network(addr: str) -> ipaddress.IPv4Network | ipaddress.IPv6Network | None:
    try:
        return ipaddress.ip_network(addr, strict=False)
    except ValueError:
        return None


def _is_loopback_addr(addr: str) -> bool:
    al = addr.lower()
    if al in ("local", "localhost", "127.0.0.1/32", "127.0.0.0/8", "127.0.0.1/8", "::1/128"):
        return True
    net = _to_network(addr)
    return bool(net is not None and net.is_loopback)


def _type_covers(earlier: str, later: str) -> bool:
    if earlier == later:
        return True
    # 'host' matches both SSL and non-SSL TCP connections
    if earlier == "host" and later in ("hostssl", "hostnossl", "hostgssenc", "hostnogssenc"):
        return True
    return False


def _field_covers(earlier: str, later: str) -> bool:
    if earlier == "all" or earlier == later:
        return True
    e_set = {x.strip() for x in earlier.split(",")}
    l_set = {x.strip() for x in later.split(",")}
    return "all" in e_set or l_set.issubset(e_set)


def _addr_covers(earlier: str, later: str) -> bool:
    if earlier == later:
        return True
    if earlier == "all":
        return True
    n_e = _to_network(earlier)
    n_l = _to_network(later)
    if n_e is not None and n_l is not None and n_e.version == n_l.version:
        return n_l.subnet_of(n_e)
    return False


def parse_pg_hba(text: str) -> tuple[list[dict], list[tuple[int, str, str]]]:
    rules: list[dict] = []
    includes: list[tuple[int, str, str]] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        try:
            toks = shlex.split(s, comments=True)
        except ValueError:
            if "#" in s:
                s = s.split("#", 1)[0].strip()
            toks = s.split()
        if not toks:
            continue
        head = toks[0].lower()
        if head in INCLUDE_DIRECTIVES and len(toks) >= 2:
            includes.append((lineno, head, toks[1]))
            continue
        if len(toks) < 4 or head not in VALID_TYPES:
            continue
        db, user = toks[1], toks[2]
        if head == "local":
            addr = "local"
            method = toks[3].lower()
        else:
            if len(toks) < 5:
                continue
            raw_addr = toks[3]
            # Support split IP + netmask syntax: e.g., 10.0.0.0 255.0.0.0 scram-sha-256
            if len(toks) >= 6 and _is_ip_literal(raw_addr) and _is_ip_literal(toks[4]):
                try:
                    net = ipaddress.ip_network(f"{raw_addr}/{toks[4]}", strict=False)
                    addr = str(net)
                except ValueError:
                    addr = f"{raw_addr}/{toks[4]}"
                method = toks[5].lower()
            else:
                addr = raw_addr
                method = toks[4].lower()
        rules.append({"line": lineno, "type": head, "db": db, "user": user, "addr": addr, "method": method})
    return rules, includes


def audit_pg_hba(text: str) -> list[dict]:
    findings: list[dict] = []
    rules, includes = parse_pg_hba(text)

    def add(rule: str, sev: str, line: int, msg: str) -> None:
        findings.append({"rule": rule, "severity": sev, "line": line, "message": msg})

    for ln, inc_kind, target in includes:
        add(
            "HBA-007",
            "LOW",
            ln,
            f"External HBA directive '{inc_kind} {target}' is not expanded offline; audit referenced files separately.",
        )

    prior_rules: list[dict] = []
    for r in rules:
        ln, ct, db, usr, addr, meth = r["line"], r["type"], r["db"], r["user"], r["addr"], r["method"]
        # HBA-001: trust or cleartext password auth
        if meth == "trust":
            add("HBA-001", "CRITICAL", ln, f"Rule uses 'trust' authentication (no password/cert required) for {db}/{usr} from {addr}.")
        elif meth == "password":
            add("HBA-001", "HIGH", ln, f"Rule uses cleartext 'password' authentication for {db}/{usr}; migrate to scram-sha-256.")
        elif meth == "md5":
            add("HBA-002", "MEDIUM", ln, f"Rule uses legacy 'md5' authentication for {db}/{usr}; upgrade to scram-sha-256.")

        # HBA-003: Unencrypted TCP connections (host / hostnossl) on non-loopback
        is_loopback = _is_loopback_addr(addr)
        if ct in ("host", "hostnossl") and not is_loopback and meth != "reject":
            add("HBA-003", "HIGH", ln, f"Non-loopback TCP rule uses '{ct}' instead of 'hostssl' for {addr}.")

        # HBA-004: Wildcard internet CIDR exposure
        if addr.lower() in ("0.0.0.0/0", "::/0", "all") and meth != "reject":
            add("HBA-004", "HIGH", ln, f"Rule allows connections from wildcard address '{addr}' for {db}/{usr}.")

        # HBA-005: Remote superuser access
        usr_tokens = {u.strip() for u in usr.split(",")}
        if ({"postgres", "all"} & usr_tokens) and not is_loopback and meth != "reject":
            add("HBA-005", "MEDIUM", ln, f"Remote rule permits superuser/all-user login ('{usr}') from {addr}.")

        # HBA-006: Semantic first-match-wins shadowing
        for prev in prior_rules:
            if (
                _type_covers(prev["type"], ct)
                and _field_covers(prev["db"], db)
                and _field_covers(prev["user"], usr)
                and _addr_covers(prev["addr"], addr)
            ):
                add(
                    "HBA-006",
                    "LOW",
                    ln,
                    f"Rule is shadowed by broader/identical earlier rule at line {prev['line']} (pg_hba.conf is first-match-wins).",
                )
                break
        prior_rules.append(r)

    return findings


def self_test() -> int:
    bad = """
# Insecure pg_hba.conf with split netmask, semantic shadowing, and include_dir
include_dir conf.d
host all postgres 0.0.0.0/0 trust
host "app db" app 10.0.0.0 255.0.0.0 md5
hostssl "app db" app 10.20.0.0/16 scram-sha-256
"""
    f_bad = audit_pg_hba(bad)
    rules = {x["rule"] for x in f_bad}
    assert {"HBA-001", "HBA-002", "HBA-003", "HBA-004", "HBA-005", "HBA-006", "HBA-007"}.issubset(
        rules
    ), f"Missing rules: {rules}"

    good = """
local all postgres peer
host all postgres 127.0.0.0/8 scram-sha-256
hostssl appdb appuser 10.20.0.0 255.255.0.0 scram-sha-256
host all all 0.0.0.0/0 reject
"""
    f_good = audit_pg_hba(good)
    assert len(f_good) == 0, f"Expected 0 findings, got {f_good}"
    print(
        "pghba_audit self-test: 2/2 PASS (quoted tokens, split IP+netmask, loopback /8, "
        "include_dir & semantic shadowing verified; hardened conf = 0 findings)"
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="PostgreSQL pg_hba.conf Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to pg_hba.conf")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.error("Provide a pg_hba.conf path or --self-test")
    res = audit_pg_hba(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    return 1 if any(x["severity"] in ("HIGH", "CRITICAL") for x in res) else 0


if __name__ == "__main__":
    raise SystemExit(main())
