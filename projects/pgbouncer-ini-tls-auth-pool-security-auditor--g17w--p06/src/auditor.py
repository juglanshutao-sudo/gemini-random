"""PgBouncer pgbouncer.ini Authentication, TLS & Admin Exposure Security Auditor."""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List


SEV_ORDER = {"NONE": 0, "INFO": 1, "LOW": 2, "MEDIUM": 3, "HIGH": 4, "CRITICAL": 5}
SARIF_LEVEL = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note", "INFO": "note"}
SARIF_SEC_SCORE = {"CRITICAL": "9.0", "HIGH": "7.5", "MEDIUM": "5.0", "LOW": "3.0", "INFO": "1.0"}


def strip_inline_comment(line: str, markers=("#",)) -> str:
    in_s, in_d, esc = False, False, False
    for i, ch in enumerate(line):
        if esc:
            esc = False
            continue
        if ch == "\\" and (in_s or in_d):
            esc = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif not in_s and not in_d:
            for m in markers:
                if line.startswith(m, i):
                    return line[:i].strip()
    return line.strip()


def to_sarif(tool_name: str, config_path: str, findings: List[Dict], rule_catalog: Dict[str, str]) -> Dict:
    rules_map = {}
    results = []
    uri = Path(config_path).as_posix()
    for f in findings:
        rid = f["rule_id"]
        sev = f["severity"]
        if rid not in rules_map:
            rules_map[rid] = {
                "id": rid,
                "shortDescription": {"text": rule_catalog.get(rid, f["message"])},
                "properties": {"security-severity": SARIF_SEC_SCORE.get(sev, "5.0")},
            }
        results.append({
            "ruleId": rid,
            "level": SARIF_LEVEL.get(sev, "warning"),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": uri},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "semanticVersion": "1.0.0", "rules": list(rules_map.values())}},
            "results": results,
        }],
    }


def cli_main(tool_name: str, audit_fn, rule_catalog: Dict[str, str], argv=None) -> int:
    parser = argparse.ArgumentParser(description=f"{tool_name} - Static Security Configuration Auditor")
    parser.add_argument("config_file", help="Path to configuration file to audit")
    parser.add_argument("--format", choices=["json", "sarif", "text"], default="text")
    parser.add_argument("--fail-on", choices=["NONE", "INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default="HIGH")
    args = parser.parse_args(argv)
    p = Path(args.config_file)
    if not p.is_file():
        print(f"Error: file not found: {args.config_file}", file=sys.stderr)
        return 2
    text = p.read_text(encoding="utf-8", errors="replace")
    findings = audit_fn(text)
    if args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, args.config_file, findings, rule_catalog), indent=2))
    elif args.format == "json":
        print(json.dumps({"tool": tool_name, "file": args.config_file, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")
        if not findings:
            print("OK: no security findings.")
    thresh = SEV_ORDER[args.fail_on]
    if thresh > 0 and any(SEV_ORDER.get(f["severity"], 0) >= thresh for f in findings):
        return 1
    return 0


RULE_CATALOG = {
    "PGBOUNCER-AUTH-001": "Weak auth_type (trust/any/plain/md5); enforce scram-sha-256 or cert.",
    "PGBOUNCER-TLS-001": "client_tls_sslmode or server_tls_sslmode allows plaintext or unverified TLS.",
    "PGBOUNCER-NET-001": "listen_addr exposed on wildcard * / 0.0.0.0 without required client TLS.",
    "PGBOUNCER-ADMIN-001": "Overly permissive admin_users (postgres/root) or auth_query missing least-privilege.",
}


def audit_pgbouncer_ini(text: str) -> List[Dict]:
    findings: List[Dict] = []
    sec = ""
    kv: Dict[str, tuple[str, int]] = {}
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = strip_inline_comment(raw, (";", "#"))
        if not line:
            continue
        m_sec = re.match(r"^\[([^\]]+)\]$", line)
        if m_sec:
            sec = m_sec.group(1).strip().lower()
            continue
        if sec == "pgbouncer" and "=" in line:
            k, v = line.split("=", 1)
            kv[k.strip().lower()] = (v.strip().strip('"').strip("'"), lineno)

    auth_type, ln_auth = kv.get("auth_type", ("", 1))
    if auth_type.lower() in ("", "trust", "any", "plain", "md5"):
        sev = "CRITICAL" if auth_type.lower() in ("trust", "any", "plain") else "HIGH"
        findings.append({"rule_id": "PGBOUNCER-AUTH-001", "severity": sev, "line": ln_auth,
                         "message": f"Weak or missing auth_type='{auth_type or 'unset'}'; use scram-sha-256 or cert."})

    c_tls, ln_ct = kv.get("client_tls_sslmode", ("disable", 1))
    if c_tls.lower() not in ("require", "verify-ca", "verify-full"):
        findings.append({"rule_id": "PGBOUNCER-TLS-001", "severity": "HIGH", "line": ln_ct,
                         "message": f"client_tls_sslmode='{c_tls}' permits unencrypted client connections."})

    s_tls, ln_st = kv.get("server_tls_sslmode", ("disable", 1))
    if s_tls.lower() not in ("verify-ca", "verify-full"):
        findings.append({"rule_id": "PGBOUNCER-TLS-001", "severity": "HIGH", "line": ln_st,
                         "message": f"server_tls_sslmode='{s_tls}' does not verify PostgreSQL server certificates."})

    listen_addr, ln_la = kv.get("listen_addr", ("", 1))
    if any(tok.strip() in ("*", "0.0.0.0", "::") for tok in listen_addr.split(",")):
        if c_tls.lower() not in ("require", "verify-ca", "verify-full"):
            findings.append({"rule_id": "PGBOUNCER-NET-001", "severity": "CRITICAL", "line": ln_la,
                             "message": "listen_addr exposed on wildcard without mandatory client TLS."})

    admin_users, ln_au = kv.get("admin_users", ("", 1))
    admins = [u.strip().lower() for u in admin_users.split(",") if u.strip()]
    if any(u in ("root", "all", "*") for u in admins):
        findings.append({"rule_id": "PGBOUNCER-ADMIN-001", "severity": "MEDIUM", "line": ln_au,
                         "message": f"Overly broad admin_users: {admin_users}."})
    return findings


def main(argv=None) -> int:
    return cli_main("pgbouncer-ini-security-auditor", audit_pgbouncer_ini, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
