#!/usr/bin/env python3
"""Logto Open-Source OIDC/IAM .env Production Security Auditor.

Audits Logto environment configurations for production hardening:
NODE_ENV, TRUST_PROXY_HEADER, ENDPOINT/ADMIN_ENDPOINT HTTPS,
DB_URL/REDIS_URL credentials & remote SSL enforcement,
ADMIN_DISABLE_LOCALHOST, and cross-key secret reuse.
"""
import argparse
import ipaddress
import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "postgres", "logto-db"}
STRONG_SSLMODES = {"require", "verify-ca", "verify-full"}
WEAK_SECRETS = {"", "password", "secret", "changeme", "logto", "admin", "default", "postgres"}


def parse_env_text(text: str) -> dict:
    env = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        elif " #" in v or "\t#" in v:
            v = v.split("#", 1)[0].strip()
        env[k] = v
    return env


def is_weak_secret(val: str, min_len: int = 16) -> bool:
    v = (val or "").strip()
    return not v or v.lower() in WEAK_SECRETS or len(v) < min_len or len(set(v)) < 6


def audit_env(env: dict) -> list:
    findings = []

    def add(rule_id, severity, key, message, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "key": key,
            "message": message, "remediation": remediation,
        })

    # 1. NODE_ENV
    if env.get("NODE_ENV", "").lower() != "production":
        add("LOGTO-001", "HIGH", "NODE_ENV",
            f"NODE_ENV 当前为 '{env.get('NODE_ENV', '')}'，未设置为 production。",
            "设置 NODE_ENV=production。")

    # 2. ENDPOINT & ADMIN_ENDPOINT HTTPS
    for key in ("ENDPOINT", "ADMIN_ENDPOINT"):
        url = env.get(key, "").strip()
        if not url:
            add("LOGTO-002", "HIGH", key,
                f"未配置 {key}，OIDC issuer 与回调校验将退回默认本地地址。",
                f"配置 https:// 开头的生产 {key}。")
        else:
            p = urlparse(url)
            host = (p.hostname or "").lower()
            if p.scheme != "https" and host not in LOCAL_HOSTS:
                add("LOGTO-003", "CRITICAL", key,
                    f"OIDC 身份端点 {key} ({url}) 未使用 HTTPS，授权码与 Cookie 存在劫持风险。",
                    f"将 {key} 升级为 https:// 并置于 TLS 反向代理之后。")

    # 3. TRUST_PROXY_HEADER when using HTTPS endpoint behind proxy
    ep = env.get("ENDPOINT", "").strip()
    try:
        ep_scheme = urlparse(ep).scheme.lower()
    except ValueError:
        ep_scheme = ""
    if ep_scheme == "https" and env.get("TRUST_PROXY_HEADER", "").lower() not in ("1", "true"):
        add("LOGTO-004", "MEDIUM", "TRUST_PROXY_HEADER",
            "HTTPS 反向代理部署未启用 TRUST_PROXY_HEADER=1，可能导致 Secure Cookie 无法下发。",
            "在可信反向代理环境下设置 TRUST_PROXY_HEADER=1。")

    # 4. DB_URL credentials & remote SSL
    db_url = env.get("DB_URL", "").strip()
    if not db_url:
        add("LOGTO-005", "CRITICAL", "DB_URL",
            "未配置 PostgreSQL 连接串 DB_URL。",
            "配置包含强密码与 SSL 参数的 postgres:// 连接串。")
    else:
        try:
            p = urlparse(db_url)
            host = (p.hostname or "").lower()
            pw = p.password or ""
        except ValueError:
            add("LOGTO-005", "CRITICAL", "DB_URL", "DB_URL 格式非法，无法解析主机或凭据。", "检查 DB_URL 语法（IPv6 主机需使用方括号）。")
            p = None
            host, pw = "", ""
        if is_weak_secret(pw, 16):
            add("LOGTO-006", "CRITICAL", "DB_URL",
                "DB_URL 中的数据库密码缺失或强度不足（需 >= 16 字符高熵密码）。",
                "更换 >= 16 位高熵 PostgreSQL 密码。")
        qs = parse_qs(p.query) if p is not None else {}
        sslmode = (qs.get("sslmode", [""])[0] or env.get("PGSSLMODE", "")).lower()
        if host and host not in LOCAL_HOSTS and sslmode not in STRONG_SSLMODES:
            add("LOGTO-007", "HIGH", "DB_URL",
                f"远程 PostgreSQL 主机 '{host}' 未强制强 TLS（当前 sslmode='{sslmode or 'unset'}'）。",
                "在 DB_URL 中追加 ?sslmode=verify-full 或设置 PGSSLMODE=require。")

    # 5. Redis URL if present
    redis_url = env.get("REDIS_URL", "").strip()
    if redis_url:
        try:
            rp = urlparse(redis_url)
            rhost = (rp.hostname or "").lower()
        except ValueError:
            add("LOGTO-008", "HIGH", "REDIS_URL", "REDIS_URL 格式非法。", "检查 REDIS_URL 语法。")
            rp = None
            rhost = ""
        if rp is not None and is_weak_secret(rp.password or "", 16):
            add("LOGTO-008", "HIGH", "REDIS_URL",
                "REDIS_URL 未配置强密码认证。",
                "为 Redis 启用密码并在 REDIS_URL 中使用 rediss://:strong_pass@host。")
        if rp is not None and rhost and rhost not in LOCAL_HOSTS and rp.scheme.lower() != "rediss":
            add("LOGTO-009", "HIGH", "REDIS_URL",
                f"远程 Redis 主机 '{rhost}' 未使用 TLS 协议 (rediss://)。",
                "将远程 REDIS_URL 切换为 rediss://。")

    # 6. Admin localhost disabled & cookie/signing secrets if externalized
    if env.get("ADMIN_DISABLE_LOCALHOST", "").lower() not in ("1", "true"):
        add("LOGTO-010", "MEDIUM", "ADMIN_DISABLE_LOCALHOST",
            "未设置 ADMIN_DISABLE_LOCALHOST=1，管理控制台仍允许本地无限制访问路径。",
            "生产环境显式设置 ADMIN_DISABLE_LOCALHOST=1。")

    # 7. Cross-key reuse between DB_URL password, REDIS_URL password, SMTP_PASS
    secrets = {}
    if db_url:
        try:
            pw = urlparse(db_url).password or ""
        except ValueError:
            pw = ""
        if pw:
            secrets["DB_URL.password"] = pw
    if redis_url:
        try:
            rpw = urlparse(redis_url).password or ""
        except ValueError:
            rpw = ""
        if rpw:
            secrets["REDIS_URL.password"] = rpw
    if env.get("SMTP_PASS", "").strip():
        secrets["SMTP_PASS"] = env["SMTP_PASS"].strip()
    seen = {}
    for k, v in secrets.items():
        if v in seen:
            add("LOGTO-011", "HIGH", k,
                f"密钥 {k} 与 {seen[v]} 复用同一口令值。",
                f"为 {k} 单独轮换高熵密码。")
        else:
            seen[v] = k

    return findings


def run_self_test():
    insecure = parse_env_text("""
NODE_ENV=development
ENDPOINT=http://auth.example.com
ADMIN_ENDPOINT=http://admin.example.com
DB_URL=postgres://logto:changeme@db.remote.internal:5432/logto
REDIS_URL=redis://:changeme@redis.remote.internal:6379
ADMIN_DISABLE_LOCALHOST=0
""")
    f_bad = audit_env(insecure)
    ids_bad = {f["rule_id"] for f in f_bad}
    for req in ["LOGTO-001", "LOGTO-003", "LOGTO-006", "LOGTO-007", "LOGTO-008", "LOGTO-009", "LOGTO-010", "LOGTO-011"]:
        assert req in ids_bad, f"Missing expected rule {req}, got {ids_bad}"

    hardened = parse_env_text("""
NODE_ENV=production
ENDPOINT=https://auth.prod.example.com
ADMIN_ENDPOINT=https://admin.prod.example.com
TRUST_PROXY_HEADER=1
DB_URL=postgres://logto:LogtoDb_9a8b7c6d5e4f3a2b@[::1]:5432/logto
REDIS_URL=rediss://:LogtoRedis_1f2e3d4c5b6a7988@redis.prod.internal:6379
ADMIN_DISABLE_LOCALHOST=1
""")
    assert audit_env(hardened) == [], f"Expected 0 findings on hardened config, got {audit_env(hardened)}"
    print("PASS: Logto .env auditor self-test passed (insecure=8 rules, hardened=0).")


def main():
    parser = argparse.ArgumentParser(description="Logto OIDC/IAM .env Production Security Auditor")
    parser.add_argument("env_file", nargs="?", help="Path to Logto .env file")
    parser.add_argument("--json", action="store_true", help="Output findings as JSON")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test suite")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.env_file:
        parser.error("Provide an env_file path or --self-test")

    with open(Path(args.env_file), "r", encoding="utf-8") as fh:
        env = parse_env_text(fh.read())
    findings = audit_env(env)
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, ensure_ascii=False, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
        print(f"Total findings: {len(findings)}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
