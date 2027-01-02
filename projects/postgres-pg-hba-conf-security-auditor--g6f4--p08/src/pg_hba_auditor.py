"""Offline PostgreSQL pg_hba.conf & postgresql.conf security auditor CLI (V2)."""

from __future__ import annotations
import argparse
import ipaddress
import json
import shlex
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

PG_FALSE = {"off", "false", "no", "0"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str


def _parse_network(addr: str, mask: str | None = None):
    if addr in ("all", "samehost", "samenet"):
        return addr
    try:
        if mask is not None:
            return ipaddress.ip_network(f"{addr}/{mask}", strict=False)
        return ipaddress.ip_network(addr, strict=False)
    except ValueError:
        return None


def _net_covers(prev_net, cur_net) -> bool:
    if prev_net == "all":
        return True
    if isinstance(prev_net, (ipaddress.IPv4Network, ipaddress.IPv6Network)) and isinstance(cur_net, type(prev_net)):
        return cur_net.subnet_of(prev_net)
    return prev_net == cur_net


def _db_covers(prev_dbs: set[str], cur_dbs: set[str]) -> bool:
    if "all" in prev_dbs:
        # In PostgreSQL, 'all' does NOT match 'replication'!
        return "replication" not in cur_dbs
    return cur_dbs.issubset(prev_dbs)


def audit_pg_hba(text: str) -> list[Finding]:
    findings: list[Finding] = []
    parsed_rules: list[dict] = []

    for lineno, raw in enumerate(text.splitlines(), 1):
        try:
            parts = shlex.split(raw, comments=True)
        except ValueError:
            parts = raw.split("#", 1)[0].split()
        if not parts:
            continue
        ctype = parts[0].lower()
        if ctype in ("include", "include_if_exists", "include_dir"):
            continue
        if len(parts) < 4:
            findings.append(Finding("PG000", "HIGH", lineno, f"Malformed pg_hba.conf rule: '{raw.strip()}'"))
            continue

        dbs = set(parts[1].split(","))
        users = set(parts[2].split(","))
        if ctype == "local":
            addr, net, method = "local", "local", parts[3].lower()
        else:
            if len(parts) < 5:
                findings.append(Finding("PG000", "HIGH", lineno, f"Host rule missing address/method: '{raw.strip()}'"))
                continue
            # Support 6-column IP + netmask format (e.g. host all all 10.0.0.0 255.0.0.0 trust)
            mask_net = _parse_network(parts[3], parts[4]) if len(parts) >= 6 and "/" not in parts[3] else None
            if mask_net is not None:
                addr, net, method = f"{parts[3]}/{parts[4]}", mask_net, parts[5].lower()
            else:
                addr, net, method = parts[3], _parse_network(parts[3]), parts[4].lower()

        if method == "trust":
            findings.append(Finding("PG001", "HIGH", lineno, f"Passwordless 'trust' authentication enabled for {ctype} {parts[1]} {parts[2]} {addr}."))
        elif method in ("password", "md5", "crypt"):
            findings.append(Finding("PG002", "HIGH", lineno, f"Weak authentication method '{method}'; migrate to 'scram-sha-256'."))

        is_wildcard_net = (addr == "all") or (isinstance(net, (ipaddress.IPv4Network, ipaddress.IPv6Network)) and net.prefixlen == 0)
        if ctype in ("host", "hostnossl", "hostnogssenc") and is_wildcard_net:
            findings.append(Finding("PG003", "HIGH", lineno, f"Public /0 wildcard rule '{ctype} ... {addr}' allows non-TLS connections; use 'hostssl' + restricted CIDR."))

        for prev in parsed_rules:
            type_match = prev["ctype"] == ctype or (prev["ctype"] == "host" and ctype in ("hostssl", "hostnossl", "hostgssenc", "hostnogssenc"))
            db_match = _db_covers(prev["dbs"], dbs)
            user_match = "all" in prev["users"] or users.issubset(prev["users"])
            net_match = (ctype == "local" and prev["ctype"] == "local") or (ctype != "local" and _net_covers(prev["net"], net))
            if type_match and db_match and user_match and net_match:
                findings.append(Finding("PG004", "MEDIUM", lineno, f"Rule is shadowed/unreachable due to broader earlier rule on line {prev['line']}."))
                break

        parsed_rules.append({"line": lineno, "ctype": ctype, "dbs": dbs, "users": users, "net": net, "method": method})
    return findings


def audit_postgresql_conf(text: str) -> list[Finding]:
    findings: list[Finding] = []
    settings: dict[str, tuple[int, str]] = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if "=" in line:
            k, v = [x.strip() for x in line.split("=", 1)]
        else:
            toks = line.split(None, 1)
            if len(toks) != 2:
                continue
            k, v = toks[0].strip(), toks[1].strip()
        settings[k.lower()] = (lineno, v.strip("'\" ").lower())

    if "ssl" in settings and settings["ssl"][1] in PG_FALSE:
        findings.append(Finding("PG005", "HIGH", settings["ssl"][0], f"ssl = {settings['ssl'][1]} disables TLS encryption."))
    if "fsync" in settings and settings["fsync"][1] in PG_FALSE:
        findings.append(Finding("PG006", "HIGH", settings["fsync"][0], f"fsync = {settings['fsync'][1]} risks unrecoverable corruption on crash."))
    if "password_encryption" in settings and settings["password_encryption"][1] == "md5":
        findings.append(Finding("PG007", "HIGH", settings["password_encryption"][0], "password_encryption = md5 is weak; use scram-sha-256."))
    if "listen_addresses" in settings and settings["listen_addresses"][1] == "*":
        findings.append(Finding("PG008", "MEDIUM", settings["listen_addresses"][0], "listen_addresses = '*' binds all interfaces; restrict or enforce hostssl."))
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
