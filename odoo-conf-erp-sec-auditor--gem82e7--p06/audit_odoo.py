#!/usr/bin/env python3
"""Odoo ERP odoo.conf offline security configuration auditor (Batch 82 P06)."""
import argparse
import json
import sys
from pathlib import Path

WEAK_PASSWORDS = {"", "admin", "odoo", "password", "123456", "changeme", "false", "none", "superadmin"}


def parse_odoo_conf(src: str) -> dict:
    cfg = {}
    for raw_line in src.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith(";") or line.startswith("["):
            continue
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.strip()
        if v and v[0] in ('"', "'"):
            q = v[0]
            out = []
            i = 1
            while i < len(v):
                if v[i] == "\\" and i + 1 < len(v):
                    out.append(v[i + 1])
                    i += 2
                    continue
                if v[i] == q:
                    break
                out.append(v[i])
                i += 1
            val = "".join(out)
        else:
            for marker in (" #", " ;", "\t#", "\t;"):
                if marker in v:
                    v = v.split(marker, 1)[0]
            # Also strip unquoted ;comment if not inside a password-like key
            if ";" in v and k.strip().lower() not in ("db_password", "admin_passwd"):
                v = v.split(";", 1)[0]
            val = v.strip()
        cfg[k.strip().lower()] = val
    return cfg


def _is_true(val: str) -> bool:
    return val.lower() in ("true", "1", "yes", "on")


def _is_false(val: str) -> bool:
    return val.lower() in ("false", "0", "no", "off")


def audit_odoo_conf(src: str) -> dict:
    cfg = parse_odoo_conf(src)
    findings = []

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({
            "id": rule_id, "severity": severity, "key": key,
            "message": message, "remediation": remediation,
        })

    admin_pw = cfg.get("admin_passwd", "")
    if not admin_pw or admin_pw.lower() in WEAK_PASSWORDS:
        add("ODOO-001", "CRITICAL", "admin_passwd",
            "admin_passwd is missing, default, or weak",
            "Set a strong pbkdf2-sha512 hashed admin_passwd.")
    elif not admin_pw.startswith("$pbkdf2-sha512$"):
        add("ODOO-002", "HIGH", "admin_passwd",
            "admin_passwd is stored in plaintext rather than $pbkdf2-sha512$ hash",
            "Replace plaintext admin_passwd with an Odoo PBKDF2-SHA512 hash.")

    if "list_db" not in cfg or _is_true(cfg.get("list_db", "true")):
        add("ODOO-003", "HIGH", "list_db",
            "list_db is enabled (or defaults to True), exposing database manager endpoints",
            "Set list_db = False in production.")

    if not _is_true(cfg.get("proxy_mode", "false")):
        add("ODOO-004", "MEDIUM", "proxy_mode",
            "proxy_mode is disabled, breaking client IP / X-Forwarded-Proto trust behind reverse proxy",
            "Run Odoo behind a TLS reverse proxy and set proxy_mode = True.")

    iface = cfg.get("http_interface", cfg.get("xmlrpc_interface", ""))
    if iface in ("", "0.0.0.0", "::"):
        add("ODOO-005", "HIGH", "http_interface",
            f"Odoo HTTP listener binds to all interfaces ({iface or 'default 0.0.0.0'})",
            "Bind http_interface = 127.0.0.1 behind a reverse proxy.")

    db_pw = cfg.get("db_password", "")
    if not db_pw or db_pw.lower() in WEAK_PASSWORDS or len(db_pw) < 10:
        add("ODOO-006", "CRITICAL", "db_password",
            "db_password is missing, weak, or shorter than 10 characters",
            "Use a strong dedicated PostgreSQL password (>= 16 chars) or peer auth.")

    dbfilter = cfg.get("dbfilter", "")
    if not dbfilter or dbfilter in (".*", "^.*$"):
        add("ODOO-007", "MEDIUM", "dbfilter",
            "dbfilter is missing or wildcard, allowing multi-tenant database enumeration",
            "Restrict dbfilter (e.g. ^%d$ or ^prod_db$).")

    log_level = cfg.get("log_level", "info").lower()
    if log_level in ("debug", "debug_sql", "debug_rpc", "debug_rpc_answer"):
        add("ODOO-008", "MEDIUM", "log_level",
            f"log_level={log_level} can leak SQL queries and RPC secrets in logs",
            "Set log_level = warn or info in production.")

    if "limit_memory_hard" not in cfg or "limit_time_cpu" not in cfg:
        add("ODOO-009", "LOW", "limit_memory_hard/limit_time_cpu",
            "Worker memory/CPU limits are not explicitly configured",
            "Configure limit_memory_hard, limit_memory_soft, and limit_time_cpu.")

    if "without_demo" in cfg and _is_false(cfg["without_demo"]):
        add("ODOO-010", "MEDIUM", "without_demo",
            "without_demo is False, risking demo accounts/data in production databases",
            "Set without_demo = all.")

    score = max(0, 100 - sum({"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 4}[f["severity"]] for f in findings))
    return {"parsed_keys": len(cfg), "score": score, "findings": findings}


def self_test():
    insecure = """[options]
admin_passwd = admin
list_db = True
proxy_mode = False
http_interface = 0.0.0.0
db_password = odoo
dbfilter = .*
log_level = debug_rpc
without_demo = False
"""
    r_bad = audit_odoo_conf(insecure)
    ids_bad = {f["id"] for f in r_bad["findings"]}
    expected = {"ODOO-001", "ODOO-003", "ODOO-004", "ODOO-005", "ODOO-006", "ODOO-007", "ODOO-008", "ODOO-009", "ODOO-010"}
    assert ids_bad == expected, f"Expected {expected}, got {ids_bad}"

    plaintext_pw = "[options]\nadmin_passwd = LongPlaintextPass12345!\nlist_db = False\nproxy_mode = True\nhttp_interface = 127.0.0.1\ndb_password = S3cur3#PgPass2027!\ndbfilter = ^prod_erp$\nlog_level = warn\nlimit_memory_hard = 2684354560\nlimit_time_cpu = 60\nwithout_demo = all\n"
    r_plain = audit_odoo_conf(plaintext_pw)
    assert [f["id"] for f in r_plain["findings"]] == ["ODOO-002"]

    hardened = plaintext_pw.replace("LongPlaintextPass12345!", "$pbkdf2-sha512$25000$abcdef$1234567890abcdef")
    r_ok = audit_odoo_conf(hardened)
    assert r_ok["findings"] == [] and r_ok["score"] == 100
    print(f"PASS P06 Odoo auditor self-test: insecure={len(r_bad['findings'])} findings, plaintext_hash_check=PASS, hardened=0 findings (score=100)")


def main():
    ap = argparse.ArgumentParser(description="Odoo odoo.conf security auditor")
    ap.add_argument("conf_file", nargs="?", help="Path to odoo.conf")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.conf_file:
        ap.error("Provide conf_file or --self-test")
    res = audit_odoo_conf(Path(args.conf_file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Odoo Security Score: {res['score']}/100 ({len(res['findings'])} findings)")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['id']} ({f['key']}): {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)


if __name__ == "__main__":
    main()
