#!/usr/bin/env python3
"""Coolify Self-Hosted PaaS .env Production Security Auditor.

Audits Coolify environment configurations for production hardening:
APP_KEY entropy, APP_DEBUG, APP_ENV, APP_URL HTTPS, database/Redis credentials,
remote DB SSL enforcement, Pusher/Soketi secrets, and cross-key secret reuse.
"""
import argparse
import base64
import ipaddress
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "coolify-db", "coolify-redis", "postgres", "redis"}
STRONG_SSLMODES = {"require", "verify-ca", "verify-full"}
WEAK_SECRETS = {
    "", "secret", "password", "changeme", "coolify", "root", "admin",
    "base64:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
    "some-random-key", "replace-me", "default",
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
        k = k.strip()
        v = v.strip()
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
    if not v or v.lower() in WEAK_SECRETS:
        return True
    if v.startswith("base64:"):
        try:
            raw_bytes = base64.b64decode(v[7:], validate=True)
            if len(raw_bytes) < 32 or len(set(raw_bytes)) < 8:
                return True
            return False
        except Exception:
            return True
    return len(v) < min_len or len(set(v)) < 6


def audit_env(env: dict) -> list:
    findings = []

    def add(rule_id, severity, key, message, remediation):
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "key": key,
            "message": message,
            "remediation": remediation,
        })

    # 1. APP_KEY
    app_key = env.get("APP_KEY", "")
    if not app_key.startswith("base64:") or is_weak_secret(app_key, 32):
        add("COOLIFY-001", "CRITICAL", "APP_KEY",
            "APP_KEY 缺失、格式非 base64: 或随机熵不足 32 字节。",
            "运行 `php artisan key:generate --show` 或 `echo base64:$(openssl rand -base64 32)` 生成高熵密钥。")

    # 2. APP_DEBUG & APP_ENV
    if env.get("APP_DEBUG", "false").lower() in ("true", "1", "yes"):
        add("COOLIFY-002", "CRITICAL", "APP_DEBUG",
            "生产环境开启了 APP_DEBUG=true，将暴露堆栈与敏感环境变量。",
            "将 APP_DEBUG 设为 false。")
    if env.get("APP_ENV", "").lower() != "production":
        add("COOLIFY-003", "HIGH", "APP_ENV",
            f"APP_ENV 当前为 '{env.get('APP_ENV', '')}'，未锁定为 production。",
            "将 APP_ENV 设为 production。")

    # 3. APP_URL HTTPS
    app_url = env.get("APP_URL", "")
    if app_url:
        p = urlparse(app_url)
        host = (p.hostname or "").lower()
        if p.scheme != "https" and host not in LOCAL_HOSTS:
            add("COOLIFY-004", "HIGH", "APP_URL",
                f"公网 APP_URL ({app_url}) 未使用 HTTPS，会话与 API Token 面临明文窃听风险。",
                "启用 TLS 反向代理并将 APP_URL 切换为 https://。")
    else:
        add("COOLIFY-004", "MEDIUM", "APP_URL",
            "未配置 APP_URL，可能导致回调链接与安全 Cookie 域异常。",
            "显式配置 https:// 开头的生产域名。")

    # 4. DB_PASSWORD & remote DB SSL
    db_pass = env.get("DB_PASSWORD", "")
    if is_weak_secret(db_pass, 16):
        add("COOLIFY-005", "CRITICAL", "DB_PASSWORD",
            "数据库密码过弱或缺失（需 >= 16 位高熵字符）。",
            "使用 `openssl rand -hex 24` 生成强数据库密码并同步更新 PostgreSQL。")

    db_url = env.get("DATABASE_URL", "")
    db_host = extract_host(db_url if db_url else env.get("DB_HOST", ""))
    sslmode = env.get("DB_SSLMODE", "").lower()
    if db_url:
        try:
            qs = parse_qs(urlparse(db_url).query)
        except ValueError:
            qs = {}
        if "sslmode" in qs and qs["sslmode"]:
            sslmode = qs["sslmode"][0].lower()
    if db_host and db_host not in LOCAL_HOSTS and sslmode not in STRONG_SSLMODES:
        add("COOLIFY-006", "HIGH", "DB_SSLMODE",
            f"远程数据库主机 '{db_host}' 未强制启用强 TLS（当前 sslmode='{sslmode or 'unset'}'）。",
            "设置 DB_SSLMODE=require 或 verify-full（或在 DATABASE_URL 中附加 ?sslmode=verify-full）。")

    # 5. Redis password
    redis_pass = env.get("REDIS_PASSWORD", "")
    if is_weak_secret(redis_pass, 16):
        add("COOLIFY-007", "HIGH", "REDIS_PASSWORD",
            "REDIS_PASSWORD 缺失或强度不足，可能导致队列与缓存被未授权访问。",
            "配置 >= 16 位随机 REDIS_PASSWORD 并启用 Redis requirepass。")

    # 6. Pusher / Soketi secret
    pusher_secret = env.get("PUSHER_APP_SECRET", "")
    if is_weak_secret(pusher_secret, 16):
        add("COOLIFY-008", "HIGH", "PUSHER_APP_SECRET",
            "实时推送密钥 PUSHER_APP_SECRET 缺失或过弱，易遭伪造频道订阅。",
            "生成 >= 24 位随机 PUSHER_APP_SECRET 并同步至 Soketi 容器。")

    # 7. Root user default password check
    root_pass = env.get("ROOT_USER_PASSWORD", "")
    if root_pass and is_weak_secret(root_pass, 16):
        add("COOLIFY-009", "CRITICAL", "ROOT_USER_PASSWORD",
            "ROOT_USER_PASSWORD 强度不足。",
            "移除 .env 中的弱初始密码并在面板中改用强密码 + 2FA。")

    # 8. Cross-key secret reuse
    secret_keys = ["APP_KEY", "DB_PASSWORD", "REDIS_PASSWORD", "PUSHER_APP_SECRET", "ROOT_USER_PASSWORD"]
    seen = {}
    for k in secret_keys:
        v = env.get(k, "").strip()
        if not v:
            continue
        if v in seen:
            add("COOLIFY-010", "HIGH", k,
                f"密钥 {k} 与 {seen[v]} 复用同一机密值，存在横向渗透放大风险。",
                f"为 {k} 单独生成独立随机密钥。")
        else:
            seen[v] = k

    # 9. SSH / Auto-update & Registry exposure
    if re.search(r"0\.0\.0\.0", env.get("APP_PORT_BIND", "")):
        add("COOLIFY-011", "MEDIUM", "APP_PORT_BIND",
            "APP_PORT_BIND 绑定在 0.0.0.0，可能绕过反向代理直接暴露管理端口。",
            "将管理端口绑定至 127.0.0.1 并经由 HTTPS 代理访问。")

    return findings


def run_self_test():
    insecure = parse_env_text("""
APP_ENV=local
APP_DEBUG=true
APP_KEY=base64:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=
APP_URL=http://paas.example.com
DB_HOST=db.remote.internal
DB_PASSWORD=changeme
REDIS_PASSWORD=changeme
PUSHER_APP_SECRET=secret
""")
    f_bad = audit_env(insecure)
    ids_bad = {f["rule_id"] for f in f_bad}
    for req in ["COOLIFY-001", "COOLIFY-002", "COOLIFY-003", "COOLIFY-004", "COOLIFY-005", "COOLIFY-006", "COOLIFY-007", "COOLIFY-008", "COOLIFY-010"]:
        assert req in ids_bad, f"Missing expected rule {req}, got {ids_bad}"

    hardened = parse_env_text("""
APP_ENV=production
APP_DEBUG=false
APP_KEY=base64:9xK2mP7qR4vW8zB1nD5fH3jL6tY0cN2pQ8sV4wX7yZ0=
APP_URL=https://coolify.prod.example.com
DB_HOST=[::1]:5432
DB_PASSWORD=ProdDb_9f8a7b6c5d4e3f2a1b0c9d8e
REDIS_PASSWORD=ProdRedis_1a2b3c4d5e6f7a8b9c0d
PUSHER_APP_SECRET=ProdPusher_5e4d3c2b1a0f9e8d7c6b
""")
    f_ok = audit_env(hardened)
    assert f_ok == [], f"Expected 0 findings on hardened IPv6-local config, got {f_ok}"

    remote_ssl_ok = dict(hardened, DB_HOST="10.20.30.40:5432", DB_SSLMODE="verify-full")
    assert audit_env(remote_ssl_ok) == [], "Remote DB with verify-full should pass"
    print("PASS: Coolify .env auditor self-test passed (insecure=9 rules, hardened=0, remote-ssl=0).")


def main():
    parser = argparse.ArgumentParser(description="Coolify .env Production Security Auditor")
    parser.add_argument("env_file", nargs="?", help="Path to Coolify .env file")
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
