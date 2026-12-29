"""Offline PostgreSQL pg_hba.conf & postgresql.conf security auditor CLI."""

from __future__ import annotations
import argparse
import ipaddress
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str


def _parse_network(addr: str):
    if addr in ("all", "samehost", "samenet"):
        return addr
    try:
        return ipaddress.ip_network(addr, strict=False)
    except ValueError:
        return None


def _net_covers(prev_net, cur_net) -> bool:
    if prev_net == "all":
        return True
    if isinstance(prev_net, (ipaddress.IPv4Network, ipaddress.IPv6Network)) and isinstance(cur_net, type(prev_net)):
        return cur_net.subnet_of(prev_net)
    return prev_net == cur_net


def audit_pg_hba(text: str) -> list[Finding]:
    findings: list[Finding] = []
    parsed_rules: list[dict] = []

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) < 4:
            findings.append(Finding("PG000", "HIGH", lineno, f"Malformed pg_hba.conf rule: '{line}'"))
            continue
        ctype = parts[0].lower()
        db, user = parts[1], parts[2]
        if ctype == "local":
            addr = "local"
            method = parts[3].lower()
        else:
            if len(parts) < 5:
                findings.append(Finding("PG000", "HIGH", lineno, f"Host rule missing address/method: '{line}'"))
                continue
            addr = parts[3]
            method = parts[4].lower()

        if method == "trust":
            findings.append(Finding("PG001", "HIGH", lineno, f"Passwordless 'trust' authentication enabled for {ctype} {db} {user} {addr}."))
        elif method in ("password", "md5", "crypt"):
            findings.append(Finding("PG002", "HIGH", lineno, f"Weak authentication method '{method}'; migrate to 'scram-sha-256'."))

        net = _parse_network(addr) if ctype != "local" else "local"
        if ctype in ("host", "hostnossl") and addr in ("0.0.0.0/0", "::/0", "all"):
            findings.append(Finding("PG003", "HIGH", lineno, f"Public wildcard rule '{ctype} ... {addr}' allows non-TLS connections; use 'hostssl' + restricted CIDR."))

        # Shadowed rule check (first matching rule wins in PostgreSQL)
        for prev in parsed_rules:
            type_match = prev["ctype"] == ctype or (prev["ctype"] == "host" and ctype in ("hostssl", "hostnossl"))
            db_match = prev["db"] == "all" or prev["db"] == db
            user_match = prev["user"] == "all" or prev["user"] == user
            net_match = (ctype == "local" and prev["ctype"] == "local") or (ctype != "local" and _net_covers(prev["net"], net))
            if type_match and db_match and user_match and net_match:
                findings.append(
                    Finding(
                        "PG004",
                        "MEDIUM",
                        lineno,
                        f"Rule is shadowed/unreachable due to broader earlier rule on line {prev['line']}.",
                    )
                )
                break

        parsed_rules.append({"line": lineno, "ctype": ctype, "db": db, "user": user, "net": net, "method": method})
    return findings


def audit_postgresql_conf(text: str) -> list[Finding]:
    findings: list[Finding] = []
    settings: dict[str, tuple[int, str]] = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if "=" not in line:
            continue
        k, v = [x.strip() for x in line.split("=", 1)]
        settings[k.lower()] = (lineno, v.strip("'\" ").lower())

    if "ssl" in settings and settings["ssl"][1] == "off":
        findings.append(Finding("PG005", "HIGH", settings["ssl"][0], "ssl = off disables TLS encryption for client connections."))
    if "fsync" in settings and settings["fsync"][1] == "off":
        findings.append(Finding("PG006", "HIGH", settings["fsync"][0], "fsync = off risks unrecoverable database corruption on crash."))
    if "password_encryption" in settings and settings["password_encryption"][1] == "md5":
        findings.append(Finding("PG007", "HIGH", settings["password_encryption"][0], "password_encryption = md5 is weak; use scram-sha-256."))
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit PostgreSQL pg_hba.conf and postgresql.conf.")
    ap.add_argument("pg_hba", help="Path to pg_hba.conf")
    ap.add_argument("--pg-conf", help="Optional path to postgresql.conf")
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args(argv)
    findings = audit_pg_hba(Path(args.pg_hba).read_text(encoding="utf-8"))
    if args.pg_conf:
        findings.extend(audit_postgresql_conf(Path(args.pg_conf).read_text(encoding="utf-8")))
    if args.as_json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} L{f.line}: {f.message}")
    return 1 if any(f.severity == "HIGH" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
