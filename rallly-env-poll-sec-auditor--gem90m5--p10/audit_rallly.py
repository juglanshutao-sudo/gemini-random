#!/usr/bin/env python3
"""Rallly Self-Hosted Scheduling Poll .env Security Auditor (P10, gem90m5)."""
import argparse
import json
import sys

WEAK_SECRETS = {"", "changeme", "secret", "password", "rallly", "123456", "your-secret-password"}


def parse_env(text):
    env = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        env[k.strip().upper()] = v.strip().strip('"').strip("'")
    return env


def audit_rallly(text):
    e = parse_env(text)
    findings = []

    def add(rid, sev, msg, rec):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": rec})

    sec = e.get("SECRET_PASSWORD", "")
    if sec.lower() in WEAK_SECRETS or len(sec) < 32:
        add("RAL-01", "CRITICAL", "SECRET_PASSWORD 缺失、为占位符或长度不足 32 字符，会话 JWT/加密密钥易遭伪造。",
            "使用 openssl rand -base64 32 生成至少 32 字符的高熵密钥。")

    base_url = e.get("NEXT_PUBLIC_BASE_URL", "")
    if not base_url.lower().startswith("https://"):
        add("RAL-02", "HIGH", f"NEXT_PUBLIC_BASE_URL 未使用 HTTPS（当前：{base_url or '空'}）。",
            "通过 TLS 反代提供服务并将 NEXT_PUBLIC_BASE_URL 设为 https:// 域名。")

    db_url = e.get("DATABASE_URL", "")
    if db_url:
        if not any(m in db_url.lower() for m in ("sslmode=require", "sslmode=verify-ca", "sslmode=verify-full")):
            add("RAL-03", "HIGH", "DATABASE_URL 未强制开启 PostgreSQL SSL（sslmode=require/verify-full）。",
                "在 DATABASE_URL 末尾追加 ?sslmode=require（或 verify-full）。")
        if any(f":{w}@" in db_url.lower() for w in ("postgres", "password", "rallly", "123456")):
            add("RAL-04", "CRITICAL", "DATABASE_URL 包含默认或弱数据库口令。",
                "更换为高熵随机数据库密码。")
    else:
        add("RAL-03", "MEDIUM", "未检测到 DATABASE_URL 配置。", "配置受保护的 PostgreSQL 连接串。")

    if e.get("SMTP_HOST") and e.get("SMTP_TLS_ENABLED", "true").lower() == "false":
        add("RAL-05", "HIGH", "SMTP_TLS_ENABLED=false，登录魔法链接邮件将明文传输。",
            "启用 SMTP TLS（端口 465/587 且 SMTP_TLS_ENABLED=true）。")

    if not e.get("ALLOWED_EMAILS", "").strip():
        add("RAL-06", "MEDIUM", "ALLOWED_EMAILS 未设置，任何外部邮箱均可注册创建投票并触发 SMTP 发信。",
            "在私有团队部署中通过 ALLOWED_EMAILS 限制允许的邮箱或企业域名通配符。")

    if not e.get("SUPPORT_EMAIL", "").strip():
        add("RAL-07", "LOW", "未设置 SUPPORT_EMAIL，用户无法获知安全或运维联系渠道。",
            "配置有效的 SUPPORT_EMAIL。")

    w = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(w[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def self_test():
    vuln = """
    SECRET_PASSWORD=changeme
    NEXT_PUBLIC_BASE_URL=http://poll.example.com
    DATABASE_URL=postgresql://postgres:postgres@db.internal:5432/rallly
    SMTP_HOST=smtp.example.com
    SMTP_TLS_ENABLED=false
    ALLOWED_EMAILS=
    """
    rv = audit_rallly(vuln)
    ids = {f["id"] for f in rv["findings"]}
    for req in ("RAL-01", "RAL-02", "RAL-03", "RAL-04", "RAL-05", "RAL-06", "RAL-07"):
        assert req in ids, f"Missing {req}"
    assert rv["score"] == 0

    safe = """
    SECRET_PASSWORD=K9mP2xQ8vL4rT7wN1bC6zH3jD5eA0sG8uY2iO4kM9pR1
    NEXT_PUBLIC_BASE_URL=https://poll.corp.example.com
    DATABASE_URL=postgresql://rallly_app:X9#mK2!qL8_vR4$pT7@db.internal:5432/rallly?sslmode=verify-full
    SMTP_HOST=smtp.corp.example.com
    SMTP_TLS_ENABLED=true
    ALLOWED_EMAILS=*@corp.example.com
    SUPPORT_EMAIL=secops@corp.example.com
    """
    rs = audit_rallly(safe)
    assert rs["total_findings"] == 0 and rs["score"] == 100, f"Unexpected: {rs}"
    print(f"RALLLY AUDITOR SELF-TEST PASS: vuln_score={rv['score']} ({len(ids)} findings), safe_score={rs['score']}")


def main():
    ap = argparse.ArgumentParser(description="Rallly .env security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide .env path or --self-test")
    with open(args.file, encoding="utf-8") as fh:
        res = audit_rallly(fh.read())
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else f"Score: {res['score']}/100 | Findings: {res['total_findings']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)


if __name__ == "__main__":
    main()
