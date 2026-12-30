"""Offline MySQL & MariaDB my.cnf Security Hardening Auditor CLI."""
import argparse
import configparser
import json
import sys
from pathlib import Path


def parse_my_cnf(text):
    """Parse my.cnf supporting valueless flag directives like skip-grant-tables."""
    cp = configparser.ConfigParser(allow_no_value=True, interpolation=None, strict=False)
    cp.read_string(text)
    sections = {}
    for sec in cp.sections():
        norm = {}
        for k, v in cp.items(sec):
            norm[k.strip().lower().replace("-", "_")] = None if v is None else v.strip()
        sections[sec.strip().lower()] = norm
    return sections


def _is_truthy(val):
    if val is None:
        return True
    return str(val).strip().lower() in ("1", "on", "true", "yes")


def audit_my_cnf_text(text):
    findings = []
    try:
        sections = parse_my_cnf(text)
    except configparser.Error as exc:
        return [{"rule": "MYS000", "severity": "HIGH", "message": f"Invalid INI syntax: {exc}"}]

    mysqld = {}
    for sec_name in ("mysqld", "mariadb", "server"):
        mysqld.update(sections.get(sec_name, {}))

    # MYS001: skip-grant-tables
    if "skip_grant_tables" in mysqld:
        findings.append({
            "rule": "MYS001",
            "severity": "CRITICAL",
            "message": "skip-grant-tables disables all authentication and privilege checks!",
        })

    # MYS002: local_infile enabled
    if "local_infile" in mysqld and _is_truthy(mysqld["local_infile"]):
        findings.append({
            "rule": "MYS002",
            "severity": "HIGH",
            "message": "local_infile is enabled, allowing arbitrary client file reads via LOAD DATA LOCAL INFILE.",
        })

    # MYS003: bind_address exposed
    bind = (mysqld.get("bind_address") or "").strip()
    if bind in ("0.0.0.0", "::", "*"):
        findings.append({
            "rule": "MYS003",
            "severity": "HIGH",
            "message": f"bind-address is '{bind}', exposing MySQL/MariaDB on all network interfaces.",
        })

    # MYS004: require_secure_transport not ON
    req_tls = mysqld.get("require_secure_transport")
    if req_tls is None or not _is_truthy(req_tls):
        findings.append({
            "rule": "MYS004",
            "severity": "HIGH",
            "message": "require_secure_transport is not ON; plaintext TCP client connections are permitted.",
        })

    # MYS005: secure_file_priv empty or missing
    sfp = mysqld.get("secure_file_priv")
    if sfp is None or sfp.strip("\"' ") == "":
        findings.append({
            "rule": "MYS005",
            "severity": "MEDIUM",
            "message": "secure_file_priv is unset or empty; set to NULL or a dedicated directory to restrict INTO OUTFILE.",
        })

    # MYS006: symbolic_links enabled
    if "symbolic_links" in mysqld and _is_truthy(mysqld["symbolic_links"]):
        findings.append({
            "rule": "MYS006",
            "severity": "MEDIUM",
            "message": "symbolic-links is enabled, permitting symlink-based file access outside datadir.",
        })

    # MYS007: sql_mode missing STRICT_TRANS_TABLES / STRICT_ALL_TABLES
    sql_mode = (mysqld.get("sql_mode") or "").upper()
    if "STRICT_TRANS_TABLES" not in sql_mode and "STRICT_ALL_TABLES" not in sql_mode:
        findings.append({
            "rule": "MYS007",
            "severity": "LOW",
            "message": "sql_mode does not include STRICT_TRANS_TABLES or STRICT_ALL_TABLES.",
        })

    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description="MySQL/MariaDB my.cnf Security Hardening Auditor")
    parser.add_argument("file", help="Path to my.cnf")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    findings = audit_my_cnf_text(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']}: {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
