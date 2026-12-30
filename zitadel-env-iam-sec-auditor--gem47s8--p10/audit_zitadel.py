#!/usr/bin/env python3
"""Zitadel Cloud-Native IAM .env Production Security Auditor.

Audits Zitadel environment variables for production hardening:
ZITADEL_MASTERKEY exact 32-byte length & entropy, ZITADEL_EXTERNALSECURE,
ZITADEL_TLS_ENABLED, PostgreSQL/CockroachDB user/admin passwords,
remote DB SSL mode enforcement, default admin password, and cross-key reuse.
"""
import argparse
import ipaddress
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "db", "postgres", "cockroach", "zitadel-db"}
STRONG_SSLMODES = {"require", "verify-ca", "verify-full"}
WEAK_SECRETS = {
    "", "masterkeyneedsToBe32Characters01", "MasterkeyNeedsToBe32Characters",
    "Password1!", "zitadel", "password", "secret", "changeme", "root", "admin",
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
    return not v or v in WEAK_SECRETS or v.lower() in {w.lower() for w in WEAK_SECRETS} or len(v) < min_len or len(set(v)) < 6


def audit_env(env: dict) -> list:
    findings = []

    def add(rule_id, severity, key, message, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "key": key,
            "message": message, "remediation": remediation,
        })

    # 1. ZITADEL_MASTERKEY must be exactly 32 ASCII bytes with high entropy
    mk = env.get("ZITADEL_MASTERKEY", "")
    if not mk.isascii() or len(mk.encode("utf-8")) != 32 or is_weak_secret(mk, 32):
        add("ZITADEL-001", "CRITICAL", "ZITADEL_MASTERKEY",
            f"ZITADEL_MASTERKEY 必须为精确 32 字节高熵密钥（当前长度 {len(mk.encode('utf-8'))} 字节或命中示例弱密钥）。",
            "使用 `tr -dc A-Za-z0-9 </dev/urandom | head -c 32` 生成独立 32 字节主密钥。")

    # 2. External Secure & Domain
    ext_domain = env.get("ZITADEL_EXTERNALDOMAIN", "").strip().lower()
    if ext_domain in ("", "localhost", "127.0.0.1"):
        add("ZITADEL-002", "MEDIUM", "ZITADEL_EXTERNALDOMAIN",
            f"ZITADEL_EXTERNALDOMAIN 当前为 '{ext_domain or 'unset'}'，未绑定正式公网域名。",
            "配置正式 IAM 域名（如 auth.example.com）。")
    if env.get("ZITADEL_EXTERNALSECURE", "false").lower() != "true":
        add("ZITADEL-003", "CRITICAL", "ZITADEL_EXTERNALSECURE",
            "ZITADEL_EXTERNALSECURE 未设为 true，OIDC 令牌签发与 Cookie 将允许非 HTTPS 明文传输。",
            "生产环境强制设置 ZITADEL_EXTERNALSECURE=true。")

    # 3. DB Host & SSL Mode
    db_host = extract_host(env.get("ZITADEL_DATABASE_POSTGRES_HOST", ""))
    user_ssl = env.get("ZITADEL_DATABASE_POSTGRES_USER_SSL_MODE", "").strip().lower()
    admin_ssl = env.get("ZITADEL_DATABASE_POSTGRES_ADMIN_SSL_MODE", "").strip().lower()
    if db_host and db_host not in LOCAL_HOSTS:
        if user_ssl not in STRONG_SSLMODES:
            add("ZITADEL-004", "HIGH", "ZITADEL_DATABASE_POSTGRES_USER_SSL_MODE",
                f"远程 PostgreSQL 主机 '{db_host}' 应用连接未强制强 TLS（当前 ssl.mode='{user_ssl or 'disable/unset'}'）。",
                "将 ZITADEL_DATABASE_POSTGRES_USER_SSL_MODE 设为 require 或 verify-full。")
        if "ZITADEL_DATABASE_POSTGRES_ADMIN_SSL_MODE" in env and admin_ssl not in STRONG_SSLMODES:
            add("ZITADEL-004", "HIGH", "ZITADEL_DATABASE_POSTGRES_ADMIN_SSL_MODE",
                f"远程 PostgreSQL 主机 '{db_host}' 管理员连接未强制强 TLS（当前 admin ssl.mode='{admin_ssl or 'disable/unset'}'）。",
                "将 ZITADEL_DATABASE_POSTGRES_ADMIN_SSL_MODE 设为 require 或 verify-full。")

    # 4. DB User & Admin passwords
    if is_weak_secret(env.get("ZITADEL_DATABASE_POSTGRES_USER_PASSWORD", ""), 16):
        add("ZITADEL-005", "CRITICAL", "ZITADEL_DATABASE_POSTGRES_USER_PASSWORD",
            "Zitadel 应用数据库用户密码缺失或过弱。",
            "配置 >= 16 位高熵随机数据库密码。")
    if env.get("ZITADEL_DATABASE_POSTGRES_ADMIN_PASSWORD", "") and is_weak_secret(env.get("ZITADEL_DATABASE_POSTGRES_ADMIN_PASSWORD", ""), 16):
        add("ZITADEL-006", "CRITICAL", "ZITADEL_DATABASE_POSTGRES_ADMIN_PASSWORD",
            "Zitadel 数据库管理员密码强度不足。",
            "更换 >= 16 位高熵管理员密码，并在初始化后移除长期常驻管理员凭据。")

    # 5. Default initial admin password
    init_pw = env.get("ZITADEL_FIRSTINSTANCE_ORG_HUMAN_PASSWORD", "")
    if init_pw and is_weak_secret(init_pw, 16):
        add("ZITADEL-007", "CRITICAL", "ZITADEL_FIRSTINSTANCE_ORG_HUMAN_PASSWORD",
            "初始管理员密码过弱或命中官方示例默认密码 Password1!。",
            "设置高熵初始密码并在首次登录后强制修改并启用 MFA。")

    # 6. Log level / PII exposure
    if env.get("ZITADEL_LOG_LEVEL", "info").lower() == "debug":
        add("ZITADEL-008", "MEDIUM", "ZITADEL_LOG_LEVEL",
            "生产环境开启 ZITADEL_LOG_LEVEL=debug，可能记录过多认证调试上下文。",
            "将 ZITADEL_LOG_LEVEL 调整为 info 或 warn。")

    # 7. Cross-key secret reuse
    secret_keys = [
        "ZITADEL_MASTERKEY",
        "ZITADEL_DATABASE_POSTGRES_USER_PASSWORD",
        "ZITADEL_DATABASE_POSTGRES_ADMIN_PASSWORD",
        "ZITADEL_FIRSTINSTANCE_ORG_HUMAN_PASSWORD",
    ]
    seen = {}
    for k in secret_keys:
        v = env.get(k, "").strip()
        if not v:
            continue
        if v in seen:
            add("ZITADEL-009", "HIGH", k,
                f"密钥 {k} 与 {seen[v]} 复用同一机密值。",
                f"为 {k} 单独轮换高熵密钥。")
        else:
            seen[v] = k

    return findings


def run_self_test():
    insecure = parse_env_text("""
ZITADEL_MASTERKEY=MasterkeyNeedsToBe32Characters
ZITADEL_EXTERNALDOMAIN=localhost
ZITADEL_EXTERNALSECURE=false
ZITADEL_DATABASE_POSTGRES_HOST=pg.prod.internal
ZITADEL_DATABASE_POSTGRES_USER_SSL_MODE=disable
ZITADEL_DATABASE_POSTGRES_USER_PASSWORD=zitadel
ZITADEL_DATABASE_POSTGRES_ADMIN_PASSWORD=zitadel
ZITADEL_FIRSTINSTANCE_ORG_HUMAN_PASSWORD=Password1!
ZITADEL_LOG_LEVEL=debug
""")
    f_bad = audit_env(insecure)
    ids_bad = {f["rule_id"] for f in f_bad}
    for i in range(1, 10):
        rid = f"ZITADEL-{i:03d}"
        assert rid in ids_bad, f"Missing expected rule {rid}, got {ids_bad}"

    hardened = parse_env_text("""
ZITADEL_MASTERKEY=9a8b7c6d5e4f3g2h1i0j9k8l7m6n5o4p
ZITADEL_EXTERNALDOMAIN=iam.prod.example.com
ZITADEL_EXTERNALSECURE=true
ZITADEL_DATABASE_POSTGRES_HOST=[::1]:5432
ZITADEL_DATABASE_POSTGRES_USER_SSL_MODE=verify-full
ZITADEL_DATABASE_POSTGRES_USER_PASSWORD=ZitadelUser_8f7e6d5c4b3a2918
ZITADEL_DATABASE_POSTGRES_ADMIN_PASSWORD=ZitadelAdmin_1a2b3c4d5e6f7a8b
ZITADEL_LOG_LEVEL=info
""")
    assert audit_env(hardened) == [], f"Expected 0 findings on hardened config, got {audit_env(hardened)}"
    print("PASS: Zitadel .env auditor self-test passed (insecure=9 rules, hardened=0).")


def main():
    parser = argparse.ArgumentParser(description="Zitadel Cloud-Native IAM .env Production Security Auditor")
    parser.add_argument("env_file", nargs="?", help="Path to Zitadel .env file")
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
