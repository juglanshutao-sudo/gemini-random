#!/usr/bin/env python3
"""Dolibarr ERP/CRM conf.php offline security configuration auditor (Batch 82 P07)."""
import argparse
import json
import re
import sys
from pathlib import Path

WEAK_SECRETS = {"", "dolibarr", "password", "admin", "123456", "root", "changeme", "secret"}


def strip_php_comments(src: str) -> str:
    out = []
    i, n = 0, len(src)
    in_quote = None
    while i < n:
        ch = src[i]
        if in_quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(src[i + 1])
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
            i += 1
        else:
            if ch in ("'", '"'):
                in_quote = ch
                out.append(ch)
                i += 1
            elif ch == "/" and i + 1 < n and src[i + 1] == "/":
                while i < n and src[i] != "\n":
                    i += 1
            elif ch == "#":
                while i < n and src[i] != "\n":
                    i += 1
            elif ch == "/" and i + 1 < n and src[i + 1] == "*":
                i += 2
                while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                    i += 1
                i += 2
            else:
                out.append(ch)
                i += 1
    return "".join(out)


def parse_dolibarr_conf(src: str) -> dict:
    clean = strip_php_comments(src)
    vars_map = {}
    pat = re.compile(
        r"""\$(dolibarr_[A-Za-z0-9_]+)\s*=\s*(?:'((?:\\.|[^'\\])*)'|"((?:\\.|[^"\\])*)"|\b(true|false|\d+)\b)\s*;""",
        re.IGNORECASE,
    )
    for m in pat.finditer(clean):
        k = m.group(1)
        if m.group(2) is not None:
            val = m.group(2).replace("\\'", "'").replace("\\\\", "\\")
        elif m.group(3) is not None:
            val = m.group(3).replace('\\"', '"').replace("\\\\", "\\")
        else:
            val = m.group(4)
        vars_map[k] = val
    return vars_map


def audit_dolibarr_conf(src: str) -> dict:
    cfg = parse_dolibarr_conf(src)
    findings = []

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({
            "id": rule_id, "severity": severity, "key": key,
            "message": message, "remediation": remediation,
        })

    if str(cfg.get("dolibarr_main_prod", "0")).lower() in ("0", "false", ""):
        add("DOLI-001", "HIGH", "$dolibarr_main_prod",
            "dolibarr_main_prod is 0 (development mode), exposing stack traces and verbose errors",
            "Set $dolibarr_main_prod = '1'; in production.")

    if str(cfg.get("dolibarr_main_force_https", "0")).lower() in ("0", "false", ""):
        add("DOLI-002", "HIGH", "$dolibarr_main_force_https",
            "dolibarr_main_force_https is disabled, permitting HTTP downgrade",
            "Set $dolibarr_main_force_https = '1'; (or '2' behind TLS proxy).")

    url_root = str(cfg.get("dolibarr_main_url_root", ""))
    if url_root.lower().startswith("http://"):
        add("DOLI-003", "HIGH", "$dolibarr_main_url_root",
            f"dolibarr_main_url_root uses plaintext HTTP ({url_root})",
            "Configure an https:// root URL.")

    db_pass = str(cfg.get("dolibarr_main_db_pass", ""))
    db_enc = str(cfg.get("dolibarr_main_db_encrypted_pass", ""))
    if not db_enc and (db_pass.lower() in WEAK_SECRETS or len(db_pass) < 10):
        add("DOLI-004", "CRITICAL", "$dolibarr_main_db_pass",
            "Database password is empty, weak, or shorter than 10 characters",
            "Use a strong DB password (>= 16 chars) or dolibarr_main_db_encrypted_pass.")

    uid = str(cfg.get("dolibarr_main_instance_unique_id", ""))
    if not uid or uid.lower() in WEAK_SECRETS or len(uid) < 16:
        add("DOLI-005", "CRITICAL", "$dolibarr_main_instance_unique_id",
            "dolibarr_main_instance_unique_id is missing or weak (< 16 chars), weakening token/hash entropy",
            "Set a 32-character cryptographically random unique instance ID.")

    if str(cfg.get("dolibarr_nocsrfcheck", "0")).strip().lower() not in ("", "0", "false"):
        add("DOLI-006", "CRITICAL", "$dolibarr_nocsrfcheck",
            "CSRF protection is disabled ($dolibarr_nocsrfcheck = '1')",
            "Set $dolibarr_nocsrfcheck = '0'; immediately.")

    if str(cfg.get("dolibarr_main_restrict_os_commands", "")).strip() == "":
        add("DOLI-007", "MEDIUM", "$dolibarr_main_restrict_os_commands",
            "dolibarr_main_restrict_os_commands is unset, leaving backup/OS command allowlist unrestricted",
            "Restrict allowed binaries explicitly (e.g. 'mysqldump, mysql, pg_dump, pg_restore').")

    auth = str(cfg.get("dolibarr_main_authentication", "")).strip().lower()
    auth_modes = [t.strip() for t in auth.split(",") if t.strip()]
    if not auth_modes or "http" in auth_modes:
        add("DOLI-008", "MEDIUM", "$dolibarr_main_authentication",
            f"Authentication mode is missing or uses basic 'http' ({auth or 'empty'})",
            "Use 'dolibarr' or hardened SSO/LDAP/OIDC authentication.")

    score = max(0, 100 - sum({"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 4}[f["severity"]] for f in findings))
    return {"parsed_keys": len(cfg), "score": score, "findings": findings}


def self_test():
    insecure = """<?php
    $dolibarr_main_url_root = 'http://erp.local/dolibarr';
    $dolibarr_main_db_pass = 'dolibarr';
    $dolibarr_main_prod = '0';
    $dolibarr_main_force_https = '0';
    $dolibarr_main_instance_unique_id = '12345';
    $dolibarr_nocsrfcheck = '1';
    $dolibarr_main_authentication = 'http';
    """
    r_bad = audit_dolibarr_conf(insecure)
    ids_bad = {f["id"] for f in r_bad["findings"]}
    expected = {f"DOLI-00{i}" for i in range(1, 9)}
    assert ids_bad == expected, f"Expected {expected}, got {ids_bad}"

    hardened = """<?php
    /* $dolibarr_nocsrfcheck = '1'; */
    $dolibarr_main_url_root = 'https://erp.example.com';
    $dolibarr_main_db_pass = 'Str0ng#ErpDbPass!2027';
    $dolibarr_main_prod = '1';
    $dolibarr_main_force_https = '1';
    $dolibarr_main_instance_unique_id = '8f3a1c9d4e2b70651a2b3c4d5e6f7081';
    $dolibarr_nocsrfcheck = '0';
    $dolibarr_main_restrict_os_commands = 'mysqldump, mysql, pg_dump';
    $dolibarr_main_authentication = 'dolibarr';
    """
    r_ok = audit_dolibarr_conf(hardened)
    assert r_ok["findings"] == [] and r_ok["score"] == 100
    print(f"PASS P07 Dolibarr auditor self-test: insecure={len(r_bad['findings'])}/8 findings (score={r_bad['score']}), hardened=0 findings (score=100)")


def main():
    ap = argparse.ArgumentParser(description="Dolibarr conf.php security auditor")
    ap.add_argument("conf_file", nargs="?", help="Path to conf/conf.php")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.conf_file:
        ap.error("Provide conf_file or --self-test")
    res = audit_dolibarr_conf(Path(args.conf_file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Dolibarr Security Score: {res['score']}/100 ({len(res['findings'])} findings)")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['id']} ({f['key']}): {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)


if __name__ == "__main__":
    main()
