#!/usr/bin/env python3
"""Healthchecks Self-Hosted Cron Monitoring .env Security Auditor (Batch 101 P05, V3)."""
import argparse, json, re, sys
from pathlib import Path
from urllib.parse import urlparse

WEAK_SECRETS = {"", "---", "changeme", "secret", "django-insecure", "test", "password", "123456"}
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}

def parse_env(text: str) -> dict:
    env = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("export ") or s.startswith("export\t"):
            s = s[6:].strip()
        if "=" not in s:
            continue
        k, v = s.split("=", 1)
        v = v.strip()
        if v and v[0] in ('"', "'"):
            q = v[0]
            end = v.find(q, 1)
            v = v[1:end] if end != -1 else v.strip(q)
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        env[k.strip()] = v
    return env

def audit_healthchecks_env(text: str) -> dict:
    env = parse_env(text)
    findings = []
    def add(rid, sev, key, msg, fix):
        findings.append({"rule_id": rid, "severity": sev, "key": key, "message": msg, "remediation": fix})

    if env.get("DEBUG", "False").lower() in ("true", "1", "yes"):
        add("HC-001", "CRITICAL", "DEBUG", "Django DEBUG=True 暴露堆栈跟踪与环境变量。", "设置 DEBUG=False。")
    sk = env.get("SECRET_KEY", "")
    if sk.lower() in WEAK_SECRETS or len(sk) < 32 or len(set(sk)) < 10:
        add("HC-002", "CRITICAL", "SECRET_KEY", "SECRET_KEY 过短、为空、低熵重复字符或为默认弱占位符，可导致会话伪造。", "使用至少 32 字符随机高熵 SECRET_KEY。")
    hosts = env.get("ALLOWED_HOSTS", "")
    if hosts.strip() == "*" or not hosts.strip():
        add("HC-003", "HIGH", "ALLOWED_HOSTS", "ALLOWED_HOSTS 为通配符 '*' 或未配置，存在 Host 头注入风险。", "限定为明确的生产域名（如 hc.example.com）。")
    site_root = env.get("SITE_ROOT", "")
    if site_root.lower().startswith("http://"):
        parsed = urlparse(site_root)
        if (parsed.hostname or "").lower() not in LOOPBACK_HOSTS:
            add("HC-004", "HIGH", "SITE_ROOT", "SITE_ROOT 使用明文 HTTP，告警链接与登录会话易遭中间人窃听。", "改为 https:// 并启用反代 TLS。")
    if env.get("REGISTRATION_OPEN", "True").lower() in ("true", "1", "yes"):
        add("HC-005", "HIGH", "REGISTRATION_OPEN", "自托管实例默认开放公开注册（REGISTRATION_OPEN=True），易被滥用发送邮件或占用监控配额。", "私有部署请设置 REGISTRATION_OPEN=False。")
    if env.get("EMAIL_USE_TLS", "").lower() not in ("true", "1") and env.get("EMAIL_USE_SSL", "").lower() not in ("true", "1") and env.get("EMAIL_HOST"):
        add("HC-006", "MEDIUM", "EMAIL_USE_TLS", "配置了外部 SMTP 但未启用 EMAIL_USE_TLS 或 EMAIL_USE_SSL。", "设置 EMAIL_USE_TLS=True（587 端口）或 EMAIL_USE_SSL=True（465 端口）。")
    if env.get("DB", "sqlite").lower() == "sqlite":
        add("HC-007", "LOW", "DB", "生产环境仍使用 SQLite，高并发 ping 写入易锁表。", "多任务监控建议迁移至 PostgreSQL（DB=postgres）。")
    if env.get("SECURE_PROXY_SSL_HEADER", "") == "" and site_root.lower().startswith("https://"):
        add("HC-008", "MEDIUM", "SECURE_PROXY_SSL_HEADER", "HTTPS 站点未配置 SECURE_PROXY_SSL_HEADER，反代后 CSRF/Cookie Secure 标记可能异常。", "在反代场景显式配置安全反代头与 CSRF_TRUSTED_ORIGINS。")

    sev_counts = {s: sum(1 for f in findings if f["severity"] == s) for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    score = max(0, 100 - sev_counts["CRITICAL"]*25 - sev_counts["HIGH"]*15 - sev_counts["MEDIUM"]*8 - sev_counts["LOW"]*4)
    return {"score": score, "severity_counts": sev_counts, "findings": findings}

def self_test():
    bad = """
export DEBUG=True # dev leftover
SECRET_KEY=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
ALLOWED_HOSTS=*
SITE_ROOT=http://localhost.evil.com
REGISTRATION_OPEN=True
EMAIL_HOST=smtp.example.com
EMAIL_USE_TLS=False
DB=sqlite
"""
    good = """
export DEBUG=False # production
SECRET_KEY="9f8e7d6c5b4a39281716151413121110abcdef0123456789"
ALLOWED_HOSTS=hc.prod.example.com
SITE_ROOT=https://hc.prod.example.com
REGISTRATION_OPEN=False
EMAIL_HOST=smtp.example.com
EMAIL_USE_TLS=True
DB=postgres
SECURE_PROXY_SSL_HEADER=HTTP_X_FORWARDED_PROTO,https
"""
    r_bad = audit_healthchecks_env(bad)
    r_good = audit_healthchecks_env(good)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    assert {"HC-001", "HC-002", "HC-003", "HC-004", "HC-005", "HC-006", "HC-007"} == ids, f"Unexpected bad: {r_bad}"
    assert r_bad["score"] <= 15
    assert len(r_good["findings"]) == 0 and r_good["score"] == 100, f"Unexpected good: {r_good}"
    print(f"HEALTHCHECKS AUDITOR V3 SELF-TEST PASS: bad_findings={len(r_bad['findings'])}, bad_score={r_bad['score']}, good_score={r_good['score']}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Healthchecks .env Security Auditor")
    ap.add_argument("path", nargs="?", help="Path to .env file")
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
    print(json.dumps(audit_healthchecks_env(content), ensure_ascii=False, indent=2))
