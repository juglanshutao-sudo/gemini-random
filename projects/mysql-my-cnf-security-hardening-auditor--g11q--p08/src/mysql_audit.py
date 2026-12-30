"""Offline MySQL & MariaDB my.cnf Security Hardening Auditor CLI (V2)."""
import argparse
import configparser
import json
import sys
from pathlib import Path

DANGEROUS_SFP_PATHS = {"/", "/etc", "/tmp", "/var/tmp"}


def _strip_unquoted_inline_comments(text):
    cleaned = []
    for raw in text.splitlines():
        in_sq = False
        in_dq = False
        out = []
        for idx, ch in enumerate(raw):
            if ch == "'" and not in_dq:
                in_sq = not in_sq
            elif ch == '"' and not in_sq:
                in_dq = not in_dq
            elif ch in ("#", ";") and not in_sq and not in_dq:
                if idx == 0 or raw[idx - 1].isspace():
                    break
            out.append(ch)
        cleaned.append("".join(out))
    return "\n".join(cleaned)


def parse_my_cnf(text):
    """Parse my.cnf supporting valueless flags, inline comments, loose_ prefix, and versioned sections."""
    cp = configparser.ConfigParser(allow_no_value=True, interpolation=None, strict=False)
    cp.read_string(_strip_unquoted_inline_comments(text))
    sections = {}
    for sec in cp.sections():
        norm = {}
        for k, v in cp.items(sec):
            nk = k.strip().lower().replace("-", "_")
            if nk.startswith("loose_"):
                nk = nk[len("loose_"):]
            norm[nk] = None if v is None else v.strip().strip("\"'")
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
    for sec_name, vals in sections.items():
        if sec_name in ("mysqld", "mariadb", "server") or sec_name.startswith(("mysqld-", "mariadb-")):
            mysqld.update(vals)

    # MYS001: skip-grant-tables enabled (ignore explicit 0/OFF)
    if "skip_grant_tables" in mysqld and _is_truthy(mysqld["skip_grant_tables"]):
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

    # MYS003: bind_address exposed (supports comma-separated list and IPv6 brackets)
    bind_raw = (mysqld.get("bind_address") or "").strip()
    bind_ips = [b.strip().strip("[]") for b in bind_raw.split(",") if b.strip()]
    if any(ip in ("0.0.0.0", "::", "*") for ip in bind_ips):
        findings.append({
            "rule": "MYS003",
            "severity": "HIGH",
            "message": f"bind-address '{bind_raw}' exposes MySQL/MariaDB on all network interfaces.",
        })

    # MYS004: require_secure_transport not ON
    req_tls = mysqld.get("require_secure_transport")
    if req_tls is None or not _is_truthy(req_tls):
        findings.append({
            "rule": "MYS004",
            "severity": "HIGH",
            "message": "require_secure_transport is not ON; plaintext TCP client connections are permitted.",
        })

    # MYS005: secure_file_priv empty, missing, or set to overly broad root/tmp/etc path
    sfp = mysqld.get("secure_file_priv")
    sfp_clean = "" if sfp is None else sfp.strip().rstrip("/") or "/"
    if sfp is None or sfp.strip() == "" or sfp_clean in DANGEROUS_SFP_PATHS:
        findings.append({
            "rule": "MYS005",
            "severity": "MEDIUM",
            "message": f"secure_file_priv is '{sfp}' (unset/empty/overly broad); set to NULL or a dedicated directory.",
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

    # MYS008: deprecated tls_version (TLSv1 / TLSv1.1)
    tls_raw = mysqld.get("tls_version") or ""
    tls_tokens = {t.strip().upper() for t in tls_raw.split(",") if t.strip()}
    if tls_tokens.intersection({"TLSV1", "TLSV1.0", "TLSV1.1"}):
        findings.append({
            "rule": "MYS008",
            "severity": "HIGH",
            "message": f"tls_version '{tls_raw}' allows deprecated TLS 1.0/1.1; restrict to TLSv1.2,TLSv1.3.",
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
