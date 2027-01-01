#!/usr/bin/env python3
"""OneDev Self-Hosted DevOps Platform server.properties Security Auditor (Batch 101 P10, V3)."""
import argparse, json, re, sys
from pathlib import Path

WEAK_PASSWORDS = {"", "onedev", "changeme", "password", "postgres", "root", "123456", "admin"}
WILDCARD_HOSTS = {"0.0.0.0", "::", "*"}

def parse_props(text: str) -> dict:
    props = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("!"):
            continue
        m = re.match(r"^([^=:]+?)\s*[=:]\s*(.*)$", s)
        if m:
            props[m.group(1).strip()] = m.group(2).strip()
    return props

def audit_onedev_props(text: str) -> dict:
    p = parse_props(text)
    findings = []
    def add(rid, sev, key, msg, fix):
        findings.append({"rule_id": rid, "severity": sev, "key": key, "message": msg, "remediation": fix})

    if p.get("http_port", "") and p.get("http_host", "") in WILDCARD_HOSTS:
        add("OD-001", "HIGH", "http_host", "OneDev 明文 HTTP 端口监听全网卡（0.0.0.0/::），即使同时启用了 https_port 仍会暴露明文凭据。", "将 http_host 绑定至 127.0.0.1 置于 TLS 反代后，或禁用明文 http_port。")
    kpw = p.get("keystore_password", "")
    if p.get("https_port", "") and (kpw.lower() in WEAK_PASSWORDS or len(kpw) < 12):
        add("OD-002", "CRITICAL", "keystore_password", "HTTPS keystore_password 为空、过短（<12 字符）或为默认弱口令。", "替换为至少 12 位高熵密钥库口令并收紧文件权限 0600。")
    db_url = p.get("hibernate_connection_url", "")
    db_url_low = db_url.lower()
    if "hsqldb" in p.get("hibernate_dialect", "").lower() or db_url_low.startswith("jdbc:hsqldb"):
        add("OD-003", "MEDIUM", "hibernate_connection_url", "生产实例仍使用嵌入式 HSQLDB，不适合高并发团队与灾备。", "迁移至外部 PostgreSQL 或 MySQL 并启用 TLS 连接。")
    if db_url_low.startswith(("jdbc:postgresql://", "jdbc:mysql://")):
        tls_disabled = ("sslmode=disable" in db_url_low or "usessl=false" in db_url_low or "sslmode=disabled" in db_url_low)
        tls_missing = ("sslmode=" not in db_url_low and "usessl=true" not in db_url_low)
        if tls_disabled or tls_missing:
            add("OD-004", "HIGH", "hibernate_connection_url", "外部数据库连接显式禁用 TLS 或未强制开启 SSL/TLS 参数。", "PostgreSQL 改为 sslmode=require/verify-full，MySQL 改为 sslMode=REQUIRED/VERIFY_IDENTITY。")
    db_pass = p.get("hibernate_connection_password", "")
    if db_url_low.startswith(("jdbc:postgresql://", "jdbc:mysql://")) and (db_pass.lower() in WEAK_PASSWORDS or len(db_pass) < 12):
        add("OD-005", "CRITICAL", "hibernate_connection_password", "外部数据库密码为空、过短（<12 字符）或为常见弱口令。", "使用高熵随机密码并通过机密管理注入。")
    if p.get("ssh_port", "") and p.get("ssh_host", "0.0.0.0") in WILDCARD_HOSTS:
        add("OD-006", "LOW", "ssh_host", "OneDev 内置 SSH 服务监听全网卡。", "建议通过防火墙限制访问源或仅绑定内网地址。")
    csec = p.get("cluster_secret", "")
    if p.get("cluster_ip", "") and (csec.lower() in WEAK_PASSWORDS or len(csec) < 12):
        add("OD-007", "HIGH", "cluster_secret", "启用集群模式（cluster_ip）但 cluster_secret 未配置或过短（<12 字符），节点间通信缺少强认证。", "为所有集群节点配置一致的高熵 cluster_secret。")

    sev_counts = {s: sum(1 for f in findings if f["severity"] == s) for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    score = max(0, 100 - sev_counts["CRITICAL"]*25 - sev_counts["HIGH"]*15 - sev_counts["MEDIUM"]*8 - sev_counts["LOW"]*4)
    return {"score": score, "severity_counts": sev_counts, "findings": findings}

def self_test():
    bad = """
http_host: 0.0.0.0
http_port=6610
https_port=6611
keystore_password=onedev
hibernate_connection_url=jdbc:mysql://db.internal:3306/onedev?useSSL=false
hibernate_connection_password=shortpw
ssh_port=6611
ssh_host=::
cluster_ip=10.0.0.5
cluster_secret=weak
"""
    good = """
http_host=127.0.0.1
http_port=6610
https_port=6611
keystore_password=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d
hibernate_connection_url=jdbc:postgresql://db.internal:5432/onedev?sslmode=verify-full
hibernate_connection_password=X9#kL2!pQ7$mR4@vT8
ssh_port=6611
ssh_host=10.0.0.5
cluster_ip=10.0.0.5
cluster_secret=f1e2d3c4b5a697887766554433221100
"""
    rb, rg = audit_onedev_props(bad), audit_onedev_props(good)
    assert len(rb["findings"]) == 6 and rb["score"] <= 5, rb
    assert len(rg["findings"]) == 0 and rg["score"] == 100, rg
    print(f"ONEDEV AUDITOR V3 SELF-TEST PASS: bad_findings={len(rb['findings'])}, bad_score={rb['score']}, good_score={rg['score']}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="OneDev server.properties Security Auditor")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); sys.exit(0)
    if not args.path:
        ap.print_help(); sys.exit(1)
    try:
        content = Path(args.path).read_text(encoding="utf-8")
    except OSError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
    print(json.dumps(audit_onedev_props(content), ensure_ascii=False, indent=2))
