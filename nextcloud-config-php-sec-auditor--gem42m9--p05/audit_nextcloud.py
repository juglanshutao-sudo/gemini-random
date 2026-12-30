#!/usr/bin/env python3
"""Static security configuration auditor for Nextcloud config.php."""
import argparse, json, re, sys
from pathlib import Path


def strip_php_comments(raw: str) -> str:
    out = []
    in_sq = in_dq = False
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if in_sq:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(raw[i + 1]); i += 2; continue
            if ch == "'":
                in_sq = False
            i += 1
        elif in_dq:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(raw[i + 1]); i += 2; continue
            if ch == '"':
                in_dq = False
            i += 1
        else:
            if ch == "'":
                in_sq = True; out.append(ch); i += 1
            elif ch == '"':
                in_dq = True; out.append(ch); i += 1
            elif ch == "/" and i + 1 < n and raw[i + 1] == "*":
                i += 2
                while i + 1 < n and not (raw[i] == "*" and raw[i + 1] == "/"):
                    if raw[i] == "\n":
                        out.append("\n")
                    i += 1
                i = min(i + 2, n)
            elif ch == "#" or (ch == "/" and i + 1 < n and raw[i + 1] == "/"):
                while i < n and raw[i] != "\n":
                    i += 1
            else:
                out.append(ch); i += 1
    return "".join(out)


def is_secret_expr(val: str) -> bool:
    v = val.strip()
    return v.startswith(("getenv(", "$_ENV[", "$_SERVER[")) or bool(re.match(r"""^['"]\$\{[A-Za-z0-9_]+\}['"]$""", v))


def audit_config(raw: str) -> dict:
    clean = strip_php_comments(raw)
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    m_td = re.search(r"""['"]trusted_domains['"]\s*=>\s*(?:array\s*\(|\[)(.*?)(?:\)|\])""", clean, flags=re.S | re.I)
    if m_td and re.search(r"""['"]\*['"]""", m_td.group(1)):
        add("NC-001", "CRITICAL", "trusted_domains contains wildcard '*' allowing Host-header poisoning.", "List only explicit production hostnames in trusted_domains.")

    if re.search(r"""['"]debug['"]\s*=>\s*true\b""", clean, flags=re.I):
        add("NC-002", "HIGH", "debug => true exposes stack traces and internal paths.", "Set 'debug' => false in production.")

    if re.search(r"""['"]overwriteprotocol['"]\s*=>\s*['"]http['"]""", clean, flags=re.I):
        add("NC-003", "HIGH", "overwriteprotocol => 'http' forces insecure cleartext redirect URLs.", "Set 'overwriteprotocol' => 'https' behind TLS.")

    if re.search(r"""['"]allow_local_remote_servers['"]\s*=>\s*true\b""", clean, flags=re.I):
        add("NC-004", "CRITICAL", "allow_local_remote_servers => true enables SSRF to RFC1918/metadata endpoints.", "Set 'allow_local_remote_servers' => false.")

    m_dbp = re.search(r"""['"]dbpassword['"]\s*=>\s*([^,\n]+)""", clean, flags=re.I)
    if m_dbp and not is_secret_expr(m_dbp.group(1)):
        val = m_dbp.group(1).strip().strip("'\"")
        if val:
            add("NC-005", "HIGH", "Hardcoded plaintext dbpassword detected in config.php.", "Inject dbpassword via getenv('NC_DB_PASS') or secret mount.")

    for key in ("secret", "passwordsalt"):
        m_s = re.search(rf"""['"]{key}['"]\s*=>\s*(['"])(.*?)\1""", clean, flags=re.I)
        if m_s and len(m_s.group(2)) < 24:
            add("NC-006", "CRITICAL", f"Weak/short Nextcloud '{key}' (<24 chars) compromises token/password security.", f"Regenerate a high-entropy '{key}' (>=32 chars).")

    if re.search(r"""['"]loglevel['"]\s*=>\s*0\b""", clean, flags=re.I):
        add("NC-007", "LOW", "loglevel => 0 (DEBUG) may record sensitive request details in nextcloud.log.", "Use loglevel => 2 (WARN) or 3 (ERROR) in production.")

    cli_m = re.search(r"""['"]overwrite\.cli\.url['"]\s*=>\s*['"]([^'"]+)['"]""", clean, flags=re.I)
    if cli_m and cli_m.group(1).lower().startswith("http://"):
        add("NC-008", "MEDIUM", f"overwrite.cli.url uses cleartext HTTP ({cli_m.group(1)}).", "Use https:// for overwrite.cli.url.")
    dbtype_m = re.search(r"""['"]dbtype['"]\s*=>\s*['"]([^'"]+)['"]""", clean, flags=re.I)
    dbpw_m = re.search(r"""['"]dbpassword['"]\s*=>\s*['"]([^'"]*)['"]""", clean, flags=re.I)
    if dbpw_m and dbpw_m.group(1) == "" and (not dbtype_m or dbtype_m.group(1).lower() != "sqlite3"):
        add("NC-009", "HIGH", "Empty dbpassword for non-SQLite database backend.", "Configure a strong database password via getenv().")

    pen = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(pen[x["severity"]] for x in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


def run_self_test():
    vuln = """<?php
$CONFIG = [
  'trusted_domains' => ['*'],
  'debug' => true,
  'overwriteprotocol' => 'http',
  'allow_local_remote_servers' => true,
  'dbpassword' => 'hunter2',
  'secret' => 'short',
  'loglevel' => 0,
];"""
    hard = """<?php
$CONFIG = [
  'trusted_domains' => ['cloud.example.com'],
  'debug' => false,
  'overwriteprotocol' => 'https',
  'allow_local_remote_servers' => false,
  'dbpassword' => getenv('NC_DB_PASSWORD'),
  'secret' => '9f8e7d6c5b4a3210fedcba9876543210abcdef0123456789',
  'loglevel' => 2,
];"""
    rv = audit_config(vuln)
    rh = audit_config(hard)
    tricky = "<?php $CONFIG = ['a' => 'x /* y', 'debug' => true, 'b' => 'z */ w', 'overwrite.cli.url' => 'http://nc.local', 'dbtype' => 'pgsql', 'dbpassword' => ''];"
    rt = audit_config(tricky)
    t_ids = {f['id'] for f in rt['findings']}
    assert {'NC-008', 'NC-009'}.issubset(t_ids) and any('debug' in f['message'].lower() for f in rt['findings']), f"Tricky regression failed: {rt}" 
    assert rv["finding_count"] >= 7 and rv["score"] == 0, f"Vuln fail: {rv}"
    assert rh["finding_count"] == 0 and rh["score"] == 100, f"Hard fail: {rh}"
    print("[PASS] Nextcloud config.php auditor self-test (2/2 assertions)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        run_self_test()
        return
    res = audit_config(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(1 if res["finding_count"] > 0 else 0)


if __name__ == "__main__":
    main()
