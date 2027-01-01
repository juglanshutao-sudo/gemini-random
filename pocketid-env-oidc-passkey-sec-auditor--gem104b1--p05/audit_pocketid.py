#!/usr/bin/env python3
"""Pocket ID Passkey OIDC .env Security Auditor (Batch 104 P05)."""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs

PLACEHOLDERS = {"changeme", "secret", "password", "your-encryption-key", "replace_me", "example", "123456", "test", "default"}


def parse_dotenv(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if not k:
            continue
        if len(v) >= 2 and v[0] in ("'", '"'):
            quote = v[0]
            out = []
            i = 1
            while i < len(v):
                if v[i] == "\\" and quote == '"' and i + 1 < len(v):
                    out.append(v[i + 1])
                    i += 2
                    continue
                if v[i] == quote:
                    break
                out.append(v[i])
                i += 1
            v = "".join(out)
        else:
            if " #" in v:
                v = v.split(" #", 1)[0].rstrip()
        env[k] = v
    return env


def is_truthy(val: str) -> bool:
    return val.strip().lower() in {"1", "true", "yes", "on"}


def audit_pocketid(text: str) -> dict:
    env = parse_dotenv(text)
    findings = []

    def add(rid, sev, key, msg, fix):
        findings.append({"rule_id": rid, "severity": sev, "key": key, "message": msg, "remediation": fix})

    # PID-001: APP_URL HTTPS check
    app_url = env.get("APP_URL", "")
    if not app_url:
        add("PID-001", "HIGH", "APP_URL", "APP_URL 未配置，WebAuthn RP ID 与 OIDC 回调 URL 可能漂移。", "设置 HTTPS 生产域名，例如 APP_URL=https://id.example.com")
    else:
        try:
            u = urlparse(app_url)
            if u.scheme.lower() != "https" or not u.netloc:
                add("PID-001", "CRITICAL", "APP_URL", f"APP_URL 使用非 HTTPS 协议 ({u.scheme or 'missing'})，WebAuthn Passkey 仅在 HTTPS 安全上下文有效且会明文暴露 OIDC 令牌。", "强制使用 https:// 协议并部署 TLS 终止。")
        except ValueError:
            add("PID-001", "HIGH", "APP_URL", "APP_URL 格式非法，无法解析 URL。", "修正为合法 HTTPS URL。")

    # PID-002: ENCRYPTION_KEY presence & strength
    enc_key = env.get("ENCRYPTION_KEY", "")
    if not enc_key:
        add("PID-002", "CRITICAL", "ENCRYPTION_KEY", "未设置 ENCRYPTION_KEY，敏感 OIDC 客户端密钥/LDAP 凭证缺乏静态加密保护。", "使用 openssl rand -base64 32 生成高熵 ENCRYPTION_KEY。")
    elif enc_key.lower() in PLACEHOLDERS or len(enc_key) < 32 or len(set(enc_key)) < 10:
        add("PID-002", "CRITICAL", "ENCRYPTION_KEY", "ENCRYPTION_KEY 过短、熵值不足或为占位符。", "替换为至少 32 字符的随机高熵密钥。")

    # PID-003: DB_CONNECTION_STRING TLS & credentials
    db_url = env.get("DB_CONNECTION_STRING", "")
    if db_url and db_url.lower().startswith(("postgres://", "postgresql://")):
        try:
            du = urlparse(db_url)
            qs = parse_qs(du.query)
            sslmode = (qs.get("sslmode", [""])[0]).lower()
            if sslmode in ("", "disable", "allow", "prefer"):
                add("PID-003", "HIGH", "DB_CONNECTION_STRING", f"PostgreSQL 连接串 sslmode={sslmode or 'unset'} 未强制 TLS 校验。", "在连接串中设置 sslmode=require 或 verify-full。")
            if du.password and (du.password.lower() in PLACEHOLDERS or len(du.password) < 12):
                add("PID-004", "HIGH", "DB_CONNECTION_STRING", "数据库密码为弱口令或占位符。", "使用 >=16 位高熵随机数据库密码。")
        except ValueError:
            add("PID-003", "MEDIUM", "DB_CONNECTION_STRING", "DB_CONNECTION_STRING 格式异常。", "检查 PostgreSQL URI 语法。")

    # PID-005: LDAP_SKIP_CERT_VERIFY
    if is_truthy(env.get("LDAP_SKIP_CERT_VERIFY", "")):
        add("PID-005", "CRITICAL", "LDAP_SKIP_CERT_VERIFY", "LDAP_SKIP_CERT_VERIFY=true 禁用 LDAPS 证书校验，易遭中间人窃取目录同步凭证。", "设为 false 并挂载企业内部 CA 证书。")

    # PID-006: ALLOW_USER_SIGNUPS
    signup = env.get("ALLOW_USER_SIGNUPS", "").strip().lower()
    if signup in ("open", "true", "1"):
        add("PID-006", "HIGH", "ALLOW_USER_SIGNUPS", f"ALLOW_USER_SIGNUPS={signup} 允许公开自助注册，陌生用户可获取 OIDC 身份访问内网应用。", "改为 disabled 或 withToken 仅限邀请注册。")

    # PID-007: TRUST_PROXY without explicit HTTPS/proxy boundary
    if is_truthy(env.get("TRUST_PROXY", "")) and not app_url.strip().lower().startswith("https://"):
        add("PID-007", "MEDIUM", "TRUST_PROXY", "启用了 TRUST_PROXY 但 APP_URL 非 HTTPS，可能被伪造 X-Forwarded-For/Proto 头绕过限流或审计日志。", "确保仅在可信反向代理后启用 TRUST_PROXY 并配合 HTTPS APP_URL。")

    # PID-008: SMTP_TLS disabled
    smtp_tls = env.get("SMTP_TLS", "").strip().lower()
    if smtp_tls in ("none", "false", "0"):
        add("PID-008", "HIGH", "SMTP_TLS", f"SMTP_TLS={smtp_tls} 导致一次性登录链接与密码重置邮件明文传输。", "设为 starttls 或 tls。")

    # PID-009: SESSION_DURATION excessively long
    sess = env.get("SESSION_DURATION", "").strip()
    if sess.isdigit() and int(sess) > 10080:
        add("PID-009", "MEDIUM", "SESSION_DURATION", f"SESSION_DURATION={sess} 分钟 (>7天) 会话有效期过长。", "建议控制在 60–1440 分钟（1小时至24小时）内。")

    # PID-010: LOG_LEVEL debug / APP_ENV development
    if env.get("LOG_LEVEL", "").strip().lower() == "debug":
        add("PID-010", "LOW", "LOG_LEVEL", "LOG_LEVEL=debug 可能在日志中泄漏 OIDC 声明与请求细节。", "生产环境设为 info 或 warn。")
    if env.get("APP_ENV", "").strip().lower() in ("dev", "development"):
        add("PID-011", "HIGH", "APP_ENV", "APP_ENV 处于开发模式，可能关闭生产安全硬化与严格 Cookie 标志。", "生产环境设为 production。")

    # PID-012: BIND_ADDRESS exposure
    host = env.get("HOST", "").strip()
    if host in ("0.0.0.0", "::"):
        add("PID-012", "MEDIUM", "HOST", f"HOST={host} 监听所有网卡接口，若无反向代理隔离将直接暴露后端端口。", "仅监听 127.0.0.1 或容器内部网络。")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"tool": "pocketid-env-oidc-passkey-sec-auditor", "score": score, "findings_count": len(findings), "findings": findings}


def self_test():
    insecure = """
    export APP_URL="http://id.internal.local"
    ENCRYPTION_KEY="changeme"
    DB_CONNECTION_STRING="postgres://pocket:password@db:5432/pocket?sslmode=disable"
    LDAP_SKIP_CERT_VERIFY=true
    ALLOW_USER_SIGNUPS=open
    SMTP_TLS=none
    SESSION_DURATION=43200
    APP_ENV=development
    LOG_LEVEL=debug
    HOST=0.0.0.0
    """
    r1 = audit_pocketid(insecure)
    ids1 = {f["rule_id"] for f in r1["findings"]}
    for must in ("PID-001", "PID-002", "PID-003", "PID-004", "PID-005", "PID-006", "PID-008", "PID-009", "PID-010", "PID-011", "PID-012"):
        assert must in ids1, f"Missing {must}"
    assert r1["score"] == 0

    secure = """
    APP_URL="https://id.corp.example"
    ENCRYPTION_KEY="k9X#mP2vL8qR5wZ1nB4tY7jC0fH6dS3aQ!"
    DB_CONNECTION_STRING="postgres://pocket:Sup3rStr0ng_DbPass99@db:5432/pocket?sslmode=verify-full"
    LDAP_SKIP_CERT_VERIFY=false
    ALLOW_USER_SIGNUPS=disabled
    SMTP_TLS=tls
    SESSION_DURATION=480
    APP_ENV=production
    LOG_LEVEL=info
    HOST=127.0.0.1
    """
    r2 = audit_pocketid(secure)
    assert r2["findings_count"] == 0 and r2["score"] == 100, f"Unexpected findings: {r2}"
    print(f"POCKETID SELF-TEST PASS: insecure_findings={r1['findings_count']}, secure_score={r2['score']}")


def main():
    ap = argparse.ArgumentParser(description="Pocket ID .env Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to Pocket ID .env file")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-test")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide a .env file path or --self-test")
    res = audit_pocketid(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Score: {res['score']}/100 ({res['findings_count']} findings)")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")


if __name__ == "__main__":
    main()
