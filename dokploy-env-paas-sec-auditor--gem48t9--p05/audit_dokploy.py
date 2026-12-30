#!/usr/bin/env python3
"""Dokploy Self-Hosted PaaS .env Production Security Auditor.

Audits Dokploy production configurations: NODE_ENV, DATABASE_URL credentials &
remote SSL enforcement, REDIS_URL credentials & TLS, BETTER_AUTH_SECRET / JWT_SECRET
entropy, APP_URL HTTPS, Traefik dashboard exposure, and cross-key secret reuse.
"""
import argparse
import ipaddress
import json
from urllib.parse import unquote, urlparse
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "dokploy-postgres", "dokploy-redis", "postgres", "redis"}
STRONG_SSLMODES = {"require", "verify-ca", "verify-full"}
WEAK_SECRETS = {"", "secret", "password", "changeme", "dokploy", "amukds4wi9001583845717ad2", "admin", "default"}


def parse_env_text(text: str) -> dict[str, str]:
    env: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 1 and v[0] in ("'", '"'):
            q = v[0]
            out_chars = []
            i = 1
            while i < len(v):
                ch = v[i]
                if q == '"' and ch == "\\" and i + 1 < len(v):
                    out_chars.append(v[i + 1])
                    i += 2
                    continue
                if ch == q:
                    break
                out_chars.append(ch)
                i += 1
            v = "".join(out_chars)
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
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
        p = urlparse(f"//{raw}") if "://" not in raw else urlparse(raw)
        return (p.hostname or "").lower()
    except ValueError:
        return ""


def is_weak_secret(val: str, min_len: int = 16) -> bool:
    v = (val or "").strip()
    return not v or v.lower() in WEAK_SECRETS or len(v) < min_len or len(set(v)) < 6


def audit_env(env: dict) -> list:
    findings = []

    def add(rule_id, severity, key, message, remediation):
        findings.append({"rule_id": rule_id, "severity": severity, "key": key, "message": message, "remediation": remediation})

    if env.get("NODE_ENV", "").lower() != "production":
        add("DOKPLOY-001", "HIGH", "NODE_ENV",
            f"NODE_ENV 当前为 '{env.get('NODE_ENV', '')}'，未锁定为 production。",
            "设置 NODE_ENV=production。")

    app_url = env.get("APP_URL", "").strip()
    if app_url:
        try:
            p = urlparse(app_url)
            if p.scheme.lower() != "https" and (p.hostname or "").lower() not in LOCAL_HOSTS:
                add("DOKPLOY-002", "HIGH", "APP_URL",
                    f"公网管理面板 APP_URL ({app_url}) 未使用 HTTPS。",
                    "启用 Traefik Let's Encrypt 证书并将 APP_URL 设为 https://。")
        except ValueError:
            add("DOKPLOY-002", "HIGH", "APP_URL", "APP_URL 格式非法。", "检查 APP_URL 语法。")

    auth_key = "BETTER_AUTH_SECRET" if env.get("BETTER_AUTH_SECRET", "").strip() else "JWT_SECRET"
    auth_secret = env.get("BETTER_AUTH_SECRET", "").strip() or env.get("JWT_SECRET", "").strip()
    if is_weak_secret(auth_secret, 32):
        add("DOKPLOY-003", "CRITICAL", "BETTER_AUTH_SECRET",
            "会话签名密钥缺失或熵不足 32 字符，攻击者可伪造管理员会话。",
            "使用 `openssl rand -hex 32` 生成高熵 BETTER_AUTH_SECRET。")

    db_url = env.get("DATABASE_URL", "").strip()
    db_pw = ""
    if not db_url:
        add("DOKPLOY-004", "CRITICAL", "DATABASE_URL", "缺失 PostgreSQL DATABASE_URL。", "配置含强口令与 SSL 的 postgres:// 连接串。")
    else:
        try:
            p = urlparse(db_url)
            host = (p.hostname or "").lower()
            db_pw = unquote(p.password or "") or ""
            if is_weak_secret(db_pw, 16):
                add("DOKPLOY-005", "CRITICAL", "DATABASE_URL",
                    "DATABASE_URL 密码过弱或命中默认 dokploy 示例密码。",
                    "使用 >= 16 位高熵随机数据库密码。")
            qs = parse_qs(p.query)
            sslmode = (qs.get("sslmode", [""])[0] or env.get("PGSSLMODE", "")).lower()
            if host and host not in LOCAL_HOSTS and sslmode not in STRONG_SSLMODES:
                add("DOKPLOY-006", "HIGH", "DATABASE_URL",
                    f"远程 PostgreSQL 主机 '{host}' 未强制强 TLS（sslmode='{sslmode or 'unset'}'）。",
                    "在 DATABASE_URL 末尾追加 ?sslmode=verify-full。")
        except ValueError:
            add("DOKPLOY-004", "CRITICAL", "DATABASE_URL", "DATABASE_URL 格式非法。", "检查 DATABASE_URL 语法。")

    redis_url = env.get("REDIS_URL", "").strip()
    redis_pw = ""
    if redis_url:
        try:
            rp = urlparse(redis_url)
            rhost = (rp.hostname or "").lower()
            redis_pw = unquote(rp.password or "") or ""
            if is_weak_secret(redis_pw, 16):
                add("DOKPLOY-007", "HIGH", "REDIS_URL", "REDIS_URL 缺失或使用弱密码。", "启用 Redis requirepass 并使用 >= 16 位强密码。")
            if rhost and rhost not in LOCAL_HOSTS and rp.scheme.lower() != "rediss":
                add("DOKPLOY-008", "HIGH", "REDIS_URL", f"远程 Redis 主机 '{rhost}' 未使用 TLS (rediss://)。", "切换为 rediss://。")
        except ValueError:
            add("DOKPLOY-007", "HIGH", "REDIS_URL", "REDIS_URL 格式非法。", "检查 REDIS_URL 语法。")

    if env.get("TRAEFIK_DASHBOARD_INSECURE", "false").lower() in ("true", "1", "yes"):
        add("DOKPLOY-009", "CRITICAL", "TRAEFIK_DASHBOARD_INSECURE",
            "开启了 TRAEFIK_DASHBOARD_INSECURE=true，将无鉴权暴露 Traefik 路由拓扑与内部服务。",
            "关闭不安全仪表盘并配置 BasicAuth + HTTPS。")

    secrets = {"BETTER_AUTH_SECRET": auth_secret, "DATABASE_URL.password": db_pw, "REDIS_URL.password": redis_pw}
    seen = {}
    for k, v in secrets.items():
        if not v:
            continue
        if v in seen:
            add("DOKPLOY-010", "HIGH", k, f"密钥 {k} 与 {seen[v]} 复用同一机密值。", f"为 {k} 单独轮换高熵密钥。")
        else:
            seen[v] = k

    return findings


def run_self_test():
    bad = parse_env_text("""
NODE_ENV=development # dev mode
APP_URL=http://dokploy.example.com
BETTER_AUTH_SECRET=changeme
DATABASE_URL=postgres://dokploy:amukds4wi9001583845717ad2@db.remote.internal:5432/dokploy
REDIS_URL=redis://:amukds4wi9001583845717ad2@redis.remote.internal:6379
TRAEFIK_DASHBOARD_INSECURE=true
""")
    ids = {f["rule_id"] for f in audit_env(bad)}
    for req in ["DOKPLOY-001", "DOKPLOY-002", "DOKPLOY-003", "DOKPLOY-005", "DOKPLOY-006", "DOKPLOY-007", "DOKPLOY-008", "DOKPLOY-009", "DOKPLOY-010"]:
        assert req in ids, f"Missing {req}, got {ids}"

    ok = parse_env_text("""
NODE_ENV=production # prod
APP_URL=HTTPS://dokploy.prod.example.com
BETTER_AUTH_SECRET=DokployAuth_9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d
DATABASE_URL=postgres://dokploy:DokployDb_1a2b3c4d5e6f7a8b@[::1]:5432/dokploy
REDIS_URL=rediss://:DokployRedis_5e4d3c2b1a0f9e8d@redis.prod.internal:6379
TRAEFIK_DASHBOARD_INSECURE=false
""")
    assert audit_env(ok) == [], f"Expected 0 findings, got {audit_env(ok)}"
    assert extract_host("::1") == "::1"
    parsed_edge = parse_env_text('A=abc#123 # real comment\nB="val#456" # trailing\nC="esc\\"quote"')
    assert parsed_edge["A"] == "abc#123" and parsed_edge["B"] == "val#456" and parsed_edge["C"] == 'esc"quote', parsed_edge
    print("PASS: Dokploy .env auditor self-test passed (insecure=9 rules, hardened=0, bare-IPv6=OK).")


def main():
    ap = argparse.ArgumentParser(description="Dokploy PaaS .env Security Auditor")
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.env_file:
        ap.error("Provide env_file or --self-test")
    with open(Path(args.env_file), "r", encoding="utf-8") as fh:
        findings = audit_env(parse_env_text(fh.read()))
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, ensure_ascii=False, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
        print(f"Total findings: {len(findings)}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
