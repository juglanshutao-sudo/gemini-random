#!/usr/bin/env python3
"""Self-hosted Supabase .env Security Auditor (Batch 72 P05).
Offline static security scanner for Supabase self-hosted Docker .env files.
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

KNOWN_WEAK_SECRETS = {
    "super-secret-jwt-token-with-at-least-32-characters-long",
    "your-super-secret-and-long-postgres-password",
    "this_password_is_insecure_and_should_be_updated",
    "upnvncouvyjrytqzjrytqzjrytqzjrytqz",
    "changeme",
    "password",
    "supabase",
    "postgres",
    "secret",
    "12345678",
}

DEMO_JWT_PREFIX = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyAgCiAgICAicm9sZSI6IC"


def _unescape_double_quoted(s: str) -> str:
    return re.sub(
        r'\\([\\nrt"])',
        lambda m: {"\\": "\\", "n": "\n", "r": "\r", "t": "\t", '"': '"'}.get(m.group(1), m.group(0)),
        s,
    )


def parse_env_text(text: str) -> dict[str, str]:
    env: dict[str, str] = {}
    cleaned = text.lstrip("\ufeff")
    for raw_line in cleaned.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key:
            continue
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            quote = val[0]
            inner = val[1:-1]
            if quote == '"':
                inner = _unescape_double_quoted(inner)
            val = inner
        else:
            val = re.sub(r"\s+#.*$", "", val).strip()
        env[key] = val
    return env


def is_truthy(val: str | None) -> bool:
    return (val or "").strip().lower() in ("true", "1", "yes", "on")


def is_local_host(host: str) -> bool:
    h = (host or "").strip().lower().strip("[]")
    if not h:
        return False
    return h in ("localhost", "127.0.0.1", "::1", "db", "postgres", "supabase-db")


def safe_parse_url(raw: str):
    try:
        return urlparse(raw.strip())
    except ValueError:
        return None


def _is_valid_jwt_shape(tok: str) -> bool:
    parts = tok.split(".")
    return len(parts) == 3 and all(len(p) > 0 for p in parts) and len(tok) >= 40


def audit_supabase_env(env: dict[str, str]) -> dict:
    findings: list[dict] = []

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "key": key,
            "message": message,
            "remediation": remediation,
        })

    # 1. JWT_SECRET
    jwt_secret = env.get("JWT_SECRET", "")
    if not jwt_secret:
        add("SB-001", "CRITICAL", "JWT_SECRET", "JWT_SECRET 未设置，GoTrue/PostgREST 无法安全签发或校验令牌。", "生成至少 32 字节的高熵随机密钥（openssl rand -base64 48）。")
    elif jwt_secret.lower() in KNOWN_WEAK_SECRETS or len(jwt_secret) < 32 or len(set(jwt_secret)) < 8:
        add("SB-001", "CRITICAL", "JWT_SECRET", "JWT_SECRET 使用官方示例默认值、长度不足 32 字符或字符熵过低，可被伪造 service_role JWT。", "替换为 >=32 字节的随机高熵字符串并重新签发 ANON_KEY 与 SERVICE_ROLE_KEY。")

    # 2. POSTGRES_PASSWORD
    pg_pass = env.get("POSTGRES_PASSWORD", "")
    if not pg_pass or pg_pass.lower() in KNOWN_WEAK_SECRETS or len(pg_pass) < 16:
        add("SB-002", "CRITICAL", "POSTGRES_PASSWORD", "POSTGRES_PASSWORD 缺失、为官方示例弱口令或长度不足 16 位。", "设置 >=16 位随机强密码（避免仅用常见词或示例值）。")

    # 3. DASHBOARD_PASSWORD
    dash_pass = env.get("DASHBOARD_PASSWORD", "")
    if not dash_pass or dash_pass.lower() in KNOWN_WEAK_SECRETS or len(dash_pass) < 12:
        add("SB-003", "HIGH", "DASHBOARD_PASSWORD", "Studio 控制台密码 DASHBOARD_PASSWORD 缺失、为默认值或过短。", "设置 >=12 位强密码，并在反向代理层叠加 IP 白名单或 SSO。")

    # 4. Demo or malformed ANON_KEY / SERVICE_ROLE_KEY
    for k in ("ANON_KEY", "SERVICE_ROLE_KEY"):
        tok = env.get(k, "").strip()
        if (
            not tok
            or tok.startswith(DEMO_JWT_PREFIX)
            or tok.lower() in ("changeme", "demo")
            or not _is_valid_jwt_shape(tok)
        ):
            add("SB-004", "CRITICAL", k, f"{k} 缺失、格式非标准三段式 JWT 或仍为 Supabase 公开演示令牌。", "使用自定义 JWT_SECRET 重新生成专属 ANON_KEY 与 SERVICE_ROLE_KEY。")

    # 5. SECRET_KEY_BASE / VAULT_ENC_KEY / PG_META_CRYPTO_KEY
    for k, min_len in (("SECRET_KEY_BASE", 64), ("VAULT_ENC_KEY", 32), ("PG_META_CRYPTO_KEY", 32)):
        val = env.get(k, "")
        if not val or val.lower() in KNOWN_WEAK_SECRETS or len(val) < min_len:
            add("SB-005", "HIGH", k, f"{k} 缺失、为弱默认值或长度不足 {min_len} 字符。", f"使用密码学安全随机源生成 >= {min_len} 字符的 {k}。")

    # 6. Public URL HTTPS enforcement
    for k in ("SITE_URL", "API_EXTERNAL_URL", "SUPABASE_PUBLIC_URL"):
        raw = env.get(k, "")
        if not raw:
            continue
        parsed = safe_parse_url(raw)
        if not parsed or not parsed.scheme or not parsed.hostname:
            add("SB-006", "MEDIUM", k, f"{k} URL 格式无效或缺少主机名，可能导致 OAuth 回调或重定向校验异常。", "配置标准 https:// 域名。")
        elif parsed.scheme.lower() != "https" and not is_local_host(parsed.hostname):
            add("SB-006", "HIGH", k, f"{k} 对非本地域名使用非 HTTPS 协议 ({parsed.scheme}://)，存在会话令牌与回调窃听风险。", "生产环境强制启用 HTTPS（TLS 1.2+）。")

    # 7. Remote Postgres TLS check
    pg_host = env.get("POSTGRES_HOST", "")
    pg_ssl = env.get("POSTGRES_SSL_MODE", env.get("PGSSLMODE", "")).strip().lower()
    if pg_host and not is_local_host(pg_host) and pg_ssl not in ("require", "verify-ca", "verify-full"):
        add("SB-007", "HIGH", "POSTGRES_HOST", f"远程数据库主机 {pg_host} 未强制 SSL（当前 sslmode={pg_ssl or '未配置'}）。", "为远程 PostgreSQL 配置 PGSSLMODE=verify-full 或 require。")

    # 8. Risky auth flags
    if is_truthy(env.get("ENABLE_ANONYMOUS_USERS")):
        add("SB-008", "MEDIUM", "ENABLE_ANONYMOUS_USERS", "已启用匿名用户登录，若 RLS 策略未区分 is_anonymous 可能导致越权访问。", "非必要时设为 false，或在所有 RLS 策略中显式校验 auth.jwt()->>'is_anonymous'。")
    if is_truthy(env.get("ENABLE_EMAIL_AUTOCONFIRM")):
        add("SB-009", "MEDIUM", "ENABLE_EMAIL_AUTOCONFIRM", "已开启邮件自动确认，攻击者可用他人邮箱批量注册并绕过归属验证。", "生产环境设为 false 并配置可靠 SMTP 发信服务。")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    penalty = sum(weights.get(f["severity"], 0) for f in findings)
    score = max(0, 100 - penalty)
    return {
        "score": score,
        "finding_count": len(findings),
        "severity_counts": {s: sum(1 for f in findings if f["severity"] == s) for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW")},
        "findings": findings,
    }


def self_test() -> None:
    vuln_env = "\ufeff" + """
    # Vulnerable Supabase self-host .env
    export POSTGRES_PASSWORD="your-super-secret-and-long-postgres-password"
    JWT_SECRET=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa # low entropy
    ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyAgCiAgICAicm9sZSI6ICJhbm9uIn0.demo
    SERVICE_ROLE_KEY=not_a_jwt
    DASHBOARD_PASSWORD=supabase
    SECRET_KEY_BASE=changeme
    VAULT_ENC_KEY=short
    PG_META_CRYPTO_KEY=short
    SITE_URL=http://
    API_EXTERNAL_URL=ws://api.example.com
    POSTGRES_HOST=10.0.5.12
    ENABLE_ANONYMOUS_USERS=true
    ENABLE_EMAIL_AUTOCONFIRM=true
    """
    res_v = audit_supabase_env(parse_env_text(vuln_env))
    assert res_v["severity_counts"]["CRITICAL"] >= 4, res_v
    assert any(f["rule_id"] == "SB-006" and f["key"] == "SITE_URL" for f in res_v["findings"]), res_v
    assert any(f["rule_id"] == "SB-006" and f["key"] == "API_EXTERNAL_URL" for f in res_v["findings"]), res_v
    assert res_v["score"] == 0, res_v

    hard_env = "\ufeff" + """
    export POSTGRES_PASSWORD="V9#kL2!pQ7@mX4$zR8&wN1"
    JWT_SECRET="c7a9f3e1b2d4068a5c7e9f1023456789abcdef0123456789abcdef0123456789"
    ANON_KEY="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJyb2xlIjoiYW5vbiJ9.custom_sig_12345"
    SERVICE_ROLE_KEY="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJyb2xlIjoic2VydmljZV9yb2xlIn0.custom_sig_67890"
    DASHBOARD_PASSWORD="M4!xT9@qW2#vK8$nP1"
    SECRET_KEY_BASE="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    VAULT_ENC_KEY="abcdef0123456789abcdef0123456789"
    PG_META_CRYPTO_KEY="9876543210fedcba9876543210fedcba"
    SITE_URL=https://app.example.com
    API_EXTERNAL_URL=https://api.example.com
    POSTGRES_HOST=db.internal.example.com
    PGSSLMODE=verify-full
    ENABLE_ANONYMOUS_USERS=false
    ENABLE_EMAIL_AUTOCONFIRM=false
    """
    res_h = audit_supabase_env(parse_env_text(hard_env))
    assert res_h["finding_count"] == 0 and res_h["score"] == 100, res_h
    print(f"SUPABASE AUDIT SELF-TEST PASS: vuln_findings={res_v['finding_count']} (score={res_v['score']}), hardened_score={res_h['score']}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Self-hosted Supabase .env Security Auditor")
    ap.add_argument("env_file", nargs="?", help="Path to .env file")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.env_file:
        ap.error("Provide env_file or --self-test")
    text = Path(args.env_file).read_text(encoding="utf-8")
    res = audit_supabase_env(parse_env_text(text))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Security Score: {res['score']}/100 | Findings: {res['finding_count']}")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']} -> {f['remediation']}")
    sys.exit(1 if res["severity_counts"]["CRITICAL"] > 0 else 0)


if __name__ == "__main__":
    main()
