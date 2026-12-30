#!/usr/bin/env python3
"""Appwrite Self-Hosted BaaS .env Production Security Auditor.

Audits Appwrite environment variables for production hardening:
_APP_OPENSSL_KEY_V1 entropy, _APP_ENV, _APP_OPTIONS_FORCE_HTTPS,
_APP_OPTIONS_ABUSE rate limiting, MariaDB/Redis passwords, remote DB SSL,
SMTP TLS, Functions executor secret, and cross-key secret reuse.
"""
import argparse
import ipaddress
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "mariadb", "redis", "appwrite-mariadb", "appwrite-redis"}
WEAK_SECRETS = {
    "", "your-secret-key", "secret", "password", "rootsecretpassword",
    "changeme", "appwrite", "default", "executor-secret",
}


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


def extract_host(raw_host: str) -> str:
    raw = (raw_host or "").strip()
    if not raw:
        return ""
    try:
        ipaddress.ip_address(raw)
        return raw.lower()
    except ValueError:
        pass
    try:
        parsed = urlparse(f"//{raw}") if "://" not in raw else urlparse(raw)
        return (parsed.hostname or "").lower()
    except ValueError:
        return ""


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

    # 1. Master encryption key
    if is_weak_secret(env.get("_APP_OPENSSL_KEY_V1", ""), 32):
        add("APPWRITE-001", "CRITICAL", "_APP_OPENSSL_KEY_V1",
            "_APP_OPENSSL_KEY_V1 缺失、为默认占位符或长度低于 32 字符，将危及所有加密凭证与 Webhook 密钥。",
            "使用 `openssl rand -hex 32` 生成独立 64 位十六进制主密钥。")

    # 2. Production mode
    if env.get("_APP_ENV", "").lower() != "production":
        add("APPWRITE-002", "HIGH", "_APP_ENV",
            f"_APP_ENV 当前为 '{env.get('_APP_ENV', '')}'，非 production 模式会暴露调试信息。",
            "设置 _APP_ENV=production。")

    # 3. Force HTTPS
    if env.get("_APP_OPTIONS_FORCE_HTTPS", "disabled").lower() != "enabled":
        add("APPWRITE-003", "HIGH", "_APP_OPTIONS_FORCE_HTTPS",
            "未启用 _APP_OPTIONS_FORCE_HTTPS=enabled，HTTP 请求可能被降级。",
            "在生产环境设置 _APP_OPTIONS_FORCE_HTTPS=enabled。")

    # 4. Abuse / rate limiting
    if env.get("_APP_OPTIONS_ABUSE", "enabled").lower() != "enabled":
        add("APPWRITE-004", "CRITICAL", "_APP_OPTIONS_ABUSE",
            "已关闭 _APP_OPTIONS_ABUSE 速率限制与防暴力破解保护。",
            "恢复 _APP_OPTIONS_ABUSE=enabled。")

    # 5. DB password & remote SSL
    if is_weak_secret(env.get("_APP_DB_PASS", ""), 16):
        add("APPWRITE-005", "CRITICAL", "_APP_DB_PASS",
            "_APP_DB_PASS 缺失或弱口令。",
            "为 Appwrite MariaDB 配置 >= 16 位高熵随机密码。")
    if "_APP_DB_ROOT_PASS" in env and is_weak_secret(env.get("_APP_DB_ROOT_PASS", ""), 16):
        add("APPWRITE-006", "CRITICAL", "_APP_DB_ROOT_PASS",
            "_APP_DB_ROOT_PASS 强度不足或使用默认 rootsecretpassword。",
            "更换高熵 MariaDB root 密码。")

    db_host = extract_host(env.get("_APP_DB_HOST", ""))
    db_ssl = env.get("_APP_DB_SSL", "").lower()
    if db_host and db_host not in LOCAL_HOSTS and db_ssl not in ("enabled", "true", "require", "verify-full"):
        add("APPWRITE-007", "HIGH", "_APP_DB_SSL",
            f"远程数据库主机 '{db_host}' 未启用 TLS（当前 _APP_DB_SSL='{db_ssl or 'unset'}'）。",
            "为远程 MariaDB 启用 TLS 加密连接并设置 _APP_DB_SSL=enabled。")

    # 6. Redis password
    if is_weak_secret(env.get("_APP_REDIS_PASS", ""), 16):
        add("APPWRITE-008", "HIGH", "_APP_REDIS_PASS",
            "_APP_REDIS_PASS 缺失或过弱，缓存与异步 Worker 队列面临未授权访问。",
            "配置 >= 16 位高熵 _APP_REDIS_PASS。")

    # 7. Executor secret
    if is_weak_secret(env.get("_APP_EXECUTOR_SECRET", ""), 24):
        add("APPWRITE-009", "CRITICAL", "_APP_EXECUTOR_SECRET",
            "_APP_EXECUTOR_SECRET 缺失或过弱，攻击者可能伪造调用内部函数执行器。",
            "生成 >= 32 字符随机 _APP_EXECUTOR_SECRET。")

    # 7b. SMTP TLS check when SMTP host configured
    smtp_host = extract_host(env.get("_APP_SMTP_HOST", ""))
    if smtp_host and smtp_host not in LOCAL_HOSTS and env.get("_APP_SMTP_SECURE", "").lower() not in ("tls", "ssl"):
        add("APPWRITE-012", "MEDIUM", "_APP_SMTP_SECURE", f"远程 SMTP 主机 '{smtp_host}' 未启用 TLS/SSL 加密。", "设置 _APP_SMTP_SECURE=tls。")

    # 8. Console whitelist / domain check
    domain = env.get("_APP_DOMAIN", "").strip().lower()
    if domain in ("", "localhost", "127.0.0.1"):
        add("APPWRITE-010", "MEDIUM", "_APP_DOMAIN",
            f"_APP_DOMAIN 当前为 '{domain or 'unset'}'，未绑定生产域名。",
            "配置正式公网域名并同步 _APP_DOMAIN_TARGET。")

    # 9. Cross-key secret reuse
    secret_keys = ["_APP_OPENSSL_KEY_V1", "_APP_DB_PASS", "_APP_DB_ROOT_PASS", "_APP_REDIS_PASS", "_APP_EXECUTOR_SECRET"]
    seen = {}
    for k in secret_keys:
        v = env.get(k, "").strip()
        if not v:
            continue
        if v in seen:
            add("APPWRITE-011", "HIGH", k,
                f"密钥 {k} 与 {seen[v]} 复用同一机密值。",
                f"为 {k} 单独轮换独立随机密钥。")
        else:
            seen[v] = k

    return findings


def run_self_test():
    insecure = parse_env_text("""
_APP_ENV=development
_APP_OPENSSL_KEY_V1=your-secret-key
_APP_OPTIONS_FORCE_HTTPS=disabled
_APP_OPTIONS_ABUSE=disabled
_APP_DB_HOST=db.cloud.example.com
_APP_DB_PASS=secret
_APP_DB_ROOT_PASS=rootsecretpassword
_APP_REDIS_PASS=secret
_APP_EXECUTOR_SECRET=executor-secret
_APP_DOMAIN=localhost
""")
    f_bad = audit_env(insecure)
    ids_bad = {f["rule_id"] for f in f_bad}
    for i in range(1, 12):
        rid = f"APPWRITE-{i:03d}"
        assert rid in ids_bad, f"Missing expected rule {rid}, got {ids_bad}"

    hardened = parse_env_text("""
_APP_ENV=production
_APP_OPENSSL_KEY_V1=8f7e6d5c4b3a291807f6e5d4c3b2a1908f7e6d5c4b3a2918
_APP_OPTIONS_FORCE_HTTPS=enabled
_APP_OPTIONS_ABUSE=enabled
_APP_DB_HOST=[::1]:3306
_APP_DB_PASS=DbPass_9a8b7c6d5e4f3a2b1c0d
_APP_DB_ROOT_PASS=RootPass_1f2e3d4c5b6a79887766
_APP_REDIS_PASS=RedisPass_4c5d6e7f8a9b0c1d2e3f
_APP_EXECUTOR_SECRET=ExecSec_7a6b5c4d3e2f1a0b9c8d7e6f5a4b3c2d
_APP_DOMAIN=baas.prod.example.com
""")
    assert audit_env(hardened) == [], f"Expected 0 findings on hardened config, got {audit_env(hardened)}"
    print("PASS: Appwrite .env auditor self-test passed (insecure=11 rules, hardened=0).")


def main():
    parser = argparse.ArgumentParser(description="Appwrite .env Production Security Auditor")
    parser.add_argument("env_file", nargs="?", help="Path to Appwrite .env file")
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
