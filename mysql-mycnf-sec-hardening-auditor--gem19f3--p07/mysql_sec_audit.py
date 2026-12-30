#!/usr/bin/env python3
"""Offline MySQL / MariaDB my.cnf Security Auditor CLI (rules MYS-001 to MYS-006, V3)."""
import argparse, json, re

def parse_ini_sections(text: str):
    sections = {}
    cur = "global"
    for raw in text.splitlines():
        line = re.sub(r"(^|\s)[#;].*$", "", raw).strip()
        if not line:
            continue
        m = re.match(r"^\[([^\]]+)\]$", line)
        if m:
            cur = m.group(1).strip().lower()
            sections.setdefault(cur, {})
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            k = k.strip().lower().replace("-", "_")
            val = v.strip()
        else:
            k = line.lower().replace("-", "_")
            val = "true"
        if k.startswith("loose_"):
            k = k[6:]
        sections.setdefault(cur, {})[k] = val
    return sections

def merge_server_sections(secs: dict) -> dict:
    merged = {}
    for name, kv in secs.items():
        if name in ("mysqld", "mariadb", "server") or name.startswith("mysqld-") or name.startswith("mariadb-"):
            merged.update(kv)
    return merged

def audit_mycnf(text: str):
    secs = parse_ini_sections(text)
    mysqld = merge_server_sections(secs)
    findings = []

    # MYS-001: skip-grant-tables
    if "skip_grant_tables" in mysqld and mysqld["skip_grant_tables"].lower() not in ("0", "false", "off", "no"):
        findings.append({"rule": "MYS-001", "severity": "CRITICAL", "msg": "服务端配置启用 skip_grant_tables，将完全绕过数据库身份认证！"})

    # MYS-002: multi-value bind-address exposed to 0.0.0.0 / * / :: / ::0 / [::]
    bind_raw = mysqld.get("bind_address", "0.0.0.0")
    bind_tokens = [tok.strip().strip('"\'').strip("[]") for tok in bind_raw.split(",") if tok.strip()]
    if any(t in ("0.0.0.0", "*", "::", "::0") for t in bind_tokens):
        findings.append({"rule": "MYS-002", "severity": "HIGH", "msg": f"bind_address={bind_raw} 将数据库监听暴露到通配网络接口。"})

    # MYS-003: local_infile enabled
    if mysqld.get("local_infile", "0").lower() in ("1", "on", "true", "yes"):
        findings.append({"rule": "MYS-003", "severity": "HIGH", "msg": "local_infile=1 允许 LOAD DATA LOCAL INFILE，存在客户端任意文件读取风险。"})

    # MYS-004: symbolic_links enabled
    if mysqld.get("symbolic_links", "0").lower() in ("1", "on", "true", "yes"):
        findings.append({"rule": "MYS-004", "severity": "MEDIUM", "msg": "symbolic_links=1 存在符号链接越权读写风险，CIS 基准要求设为 0。"})

    # MYS-005: require_secure_transport & tls_version
    if mysqld.get("require_secure_transport", "off").lower() not in ("on", "1", "true", "yes"):
        findings.append({"rule": "MYS-005", "severity": "HIGH", "msg": "未启用 require_secure_transport=ON，允许明文数据库连接。"})
    tls_ver = mysqld.get("tls_version", "")
    if re.search(r"(?<![A-Za-z0-9_.])TLSv1(?:\.0|\.1)?(?![0-9.])", tls_ver, re.I):
        findings.append({"rule": "MYS-005B", "severity": "HIGH", "msg": f"tls_version={tls_ver} 包含已弃用的 TLSv1.0/1.1。"})

    # MYS-006: secure_file_priv empty
    if "secure_file_priv" in mysqld and mysqld["secure_file_priv"].strip('"\'') == "":
        findings.append({"rule": "MYS-006", "severity": "HIGH", "msg": "secure_file_priv 为空，允许 SELECT INTO OUTFILE 写入服务器任意可写目录。"})

    return findings

BAD_SAMPLE = """
[mariadb]
skip-grant-tables
bind-address = 127.0.0.1,0.0.0.0
loose-local-infile = 1
symbolic-links = 1
require_secure_transport = OFF
tls_version = TLSv1.1,TLSv1.2
secure_file_priv = ""
"""

GOOD_SAMPLE = """
[mysqld]
bind-address = 127.0.0.1,::1
local_infile = 0
symbolic-links = 0
require_secure_transport = ON
tls_version = TLSv1.2,TLSv1.3
secure_file_priv = /var/lib/mysql-files
"""

def main():
    ap = argparse.ArgumentParser(description="Offline MySQL/MariaDB my.cnf Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        b = audit_mycnf(BAD_SAMPLE)
        g = audit_mycnf(GOOD_SAMPLE)
        assert len(b) == 7, f"Expected 7 bad findings, got {len(b)}: {b}"
        assert len(g) == 0, f"Expected 0 good findings, got {g}"
        print(json.dumps({"self_test": "PASS", "bad": len(b), "good": len(g)}))
        return
    if not args.file:
        ap.error("Provide my.cnf path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        res = audit_mycnf(f.read())
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else "\n".join(f"[{r['severity']}] {r['rule']}: {r['msg']}" for r in res) or "PASS: 0 issues found.")

if __name__ == "__main__":
    main()
