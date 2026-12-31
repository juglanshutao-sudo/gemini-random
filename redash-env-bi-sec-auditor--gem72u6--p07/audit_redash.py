#!/usr/bin/env python3
"""Self-hosted Redash .env BI Security Auditor (Batch 72 P07).
Offline static security scanner for Redash self-hosted environment files.
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

WEAK_SECRETS = {"", "c292a0a3aa32397cdb050e233733900f", "changeme", "secret", "redash", "password", "test"}


def _unescape_double_quoted(s: str) -> str:
    return re.sub(
        r'\\([\\nrt"])',
        lambda m: {"\\": "\\", "n": "\n", "r": "\r", "t": "\t", '"': '"'}.get(m.group(1), m.group(0)),
        s,
    )


def parse_env_text(text: str) -> dict[str, str]:
    env: dict[str, str] = {}
    for raw in text.lstrip("\ufeff").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if not k:
            continue
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            q = v[0]
            v = v[1:-1]
            if q == '"':
                v = _unescape_double_quoted(v)
        else:
            v = re.sub(r"\s+#.*$", "", v).strip()
        env[k] = v
    return env


def is_truthy(v: str | None) -> bool:
    return (v or "").strip().lower() in ("true", "1", "yes", "on")


def is_falsy(v: str | None) -> bool:
    return (v or "").strip().lower() in ("false", "0", "no", "off")


def is_local(host: str) -> bool:
    h = (host or "").strip().lower().strip("[]")
    if not h:
        return False
    return h in ("localhost", "127.0.0.1", "::1", "postgres", "redis")


def audit_redash_env(env: dict[str, str]) -> dict:
    findings: list[dict] = []

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "key": key,
            "message": message,
            "remediation": remediation,
        })

    # 1. Cookie & Data Source Encryption Secrets
    for key in ("REDASH_COOKIE_SECRET", "REDASH_SECRET_KEY"):
        val = env.get(key, "")
        if not val or val.lower() in WEAK_SECRETS or len(val) < 32:
            add("RD-001", "CRITICAL", key, f"{key} 缺失、为 Redash 官方示例弱密钥或长度不足 32 字符，将危及会话与数据源凭证加密。", f"使用 pwgen -1s 32 或 openssl rand -hex 32 生成独立 {key}。")
    if env.get("REDASH_COOKIE_SECRET") and env.get("REDASH_COOKIE_SECRET") == env.get("REDASH_SECRET_KEY"):
        add("RD-002", "HIGH", "REDASH_SECRET_KEY", "REDASH_COOKIE_SECRET 与 REDASH_SECRET_KEY 复用同一密钥，违背密钥隔离原则。", "为会话签发与数据库字段加密分别配置独立随机密钥。")

    # 2. Database URL credentials & remote TLS
    db_url = env.get("REDASH_DATABASE_URL", "")
    if db_url:
        try:
            u = urlparse(db_url)
            is_unix_socket = (not u.hostname) and bool(u.path)
            if not is_unix_socket:
                if (u.password or "").lower() in WEAK_SECRETS or len(u.password or "") < 12:
                    add("RD-003", "CRITICAL", "REDASH_DATABASE_URL", "REDASH_DATABASE_URL 中的数据库口令缺失或过弱。", "设置 >=12 位随机数据库强口令。")
            qs = {qk.lower(): qv for qk, qv in parse_qs(u.query).items()}
            sslmode = (qs.get("sslmode", [""])[0]).lower()
            if u.hostname and not is_local(u.hostname) and sslmode not in ("require", "verify-ca", "verify-full"):
                add("RD-004", "HIGH", "REDASH_DATABASE_URL", f"远程 PostgreSQL ({u.hostname}) 未在连接串中强制 sslmode=require/verify-full。", "在连接串追加 ?sslmode=verify-full。")
        except ValueError:
            add("RD-003", "HIGH", "REDASH_DATABASE_URL", "REDASH_DATABASE_URL 格式无法解析。", "检查 PostgreSQL 连接串格式。")

    # 3. Remote Redis auth / TLS
    redis_url = env.get("REDASH_REDIS_URL", "")
    if redis_url:
        try:
            ru = urlparse(redis_url)
            if ru.hostname and not is_local(ru.hostname):
                if not ru.password:
                    add("RD-005", "HIGH", "REDASH_REDIS_URL", f"远程 Redis ({ru.hostname}) 未配置认证密码。", "启用 Redis ACL/requirepass 并在 URL 中提供凭证。")
                if ru.scheme.lower() != "rediss":
                    add("RD-006", "MEDIUM", "REDASH_REDIS_URL", f"远程 Redis ({ru.hostname}) 未使用 rediss:// TLS 加密传输。", "启用 Redis TLS 并改用 rediss://。")
        except ValueError:
            add("RD-005", "MEDIUM", "REDASH_REDIS_URL", "REDASH_REDIS_URL 格式无法解析。", "检查 Redis 连接串格式。")

    # 4. HTTPS & XSS & CORS
    if is_falsy(env.get("REDASH_ENFORCE_HTTPS")):
        add("RD-007", "HIGH", "REDASH_ENFORCE_HTTPS", "REDASH_ENFORCE_HTTPS=false 允许明文 HTTP 访问 BI 看板。", "生产环境设为 true 并配合 TLS 反向代理。")
    if is_truthy(env.get("REDASH_ALLOW_SCRIPTS_IN_USER_INPUT")):
        add("RD-008", "CRITICAL", "REDASH_ALLOW_SCRIPTS_IN_USER_INPUT", "启用了 REDASH_ALLOW_SCRIPTS_IN_USER_INPUT=true，存在存储型 XSS 风险。", "设为 false 以禁止查询结果和文本组件执行脚本。")
    cors = env.get("REDASH_CORS_ACCESS_CONTROL_ALLOW_ORIGIN", "")
    if "*" in [x.strip() for x in cors.split(",") if x.strip()]:
        add("RD-009", "HIGH", "REDASH_CORS_ACCESS_CONTROL_ALLOW_ORIGIN", "CORS 允许任意来源 '*'，可能导致跨站数据泄露。", "限定为受信任的前端域名列表。")
    if env.get("REDASH_LOG_LEVEL", "").strip().upper() == "DEBUG":
        add("RD-010", "MEDIUM", "REDASH_LOG_LEVEL", "生产环境日志级别为 DEBUG，可能记录敏感查询参数或凭证。", "设为 INFO 或 WARNING。")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights.get(f["severity"], 0) for f in findings))
    return {
        "score": score,
        "finding_count": len(findings),
        "severity_counts": {s: sum(1 for f in findings if f["severity"] == s) for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW")},
        "findings": findings,
    }


def self_test() -> None:
    vuln = """
    export REDASH_COOKIE_SECRET=c292a0a3aa32397cdb050e233733900f
    REDASH_SECRET_KEY=c292a0a3aa32397cdb050e233733900f
    REDASH_DATABASE_URL=postgresql://redash:password@db.prod.internal/redash
    REDASH_REDIS_URL=redis://redis.prod.internal:6379/0
    REDASH_ENFORCE_HTTPS=false
    REDASH_ALLOW_SCRIPTS_IN_USER_INPUT=true
    REDASH_CORS_ACCESS_CONTROL_ALLOW_ORIGIN=https://bi.company.org, *
    REDASH_LOG_LEVEL=DEBUG
    """
    rv = audit_redash_env(parse_env_text(vuln))
    assert rv["severity_counts"]["CRITICAL"] >= 4 and rv["score"] == 0, rv
    assert any(f["rule_id"] == "RD-009" for f in rv["findings"]), rv

    hard = """
    REDASH_COOKIE_SECRET="a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4"
    REDASH_SECRET_KEY="f0e1d2c3b4a5968778695a4b3c2d1e0ff0e1d2c3"
    REDASH_DATABASE_URL="postgresql://redash:S7kP9mX2qW4nZ8vB@db.prod.internal/redash?SSLMODE=verify-full"
    REDASH_REDIS_URL="rediss://:R9vT2zL8xK4mN@redis.prod.internal:6379/0"
    REDASH_ENFORCE_HTTPS=true
    REDASH_ALLOW_SCRIPTS_IN_USER_INPUT=false
    REDASH_CORS_ACCESS_CONTROL_ALLOW_ORIGIN=https://bi.company.org
    REDASH_LOG_LEVEL=INFO
    """
    rh = audit_redash_env(parse_env_text(hard))
    assert rh["finding_count"] == 0 and rh["score"] == 100, rh

    unix_sock = """
    REDASH_COOKIE_SECRET="a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4"
    REDASH_SECRET_KEY="f0e1d2c3b4a5968778695a4b3c2d1e0ff0e1d2c3"
    REDASH_DATABASE_URL="postgresql:///redash"
    """
    ru = audit_redash_env(parse_env_text(unix_sock))
    assert ru["finding_count"] == 0 and ru["score"] == 100, ru
    print(f"REDASH AUDIT SELF-TEST PASS: vuln_findings={rv['finding_count']}, hardened_score={rh['score']}, unix_sock_score={ru['score']}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Self-hosted Redash .env BI Security Auditor")
    ap.add_argument("env_file", nargs="?", help="Path to .env file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.env_file:
        ap.error("Provide env_file or --self-test")
    res = audit_redash_env(parse_env_text(Path(args.env_file).read_text(encoding="utf-8")))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Security Score: {res['score']}/100 | Findings: {res['finding_count']}")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']} -> {f['remediation']}")
    sys.exit(1 if res["severity_counts"]["CRITICAL"] > 0 else 0)


if __name__ == "__main__":
    main()
