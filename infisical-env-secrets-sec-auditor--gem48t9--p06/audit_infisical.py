#!/usr/bin/env python3
"""Infisical Open-Source Secrets Manager .env Production Security Auditor.

Audits Infisical production configurations: ENCRYPTION_KEY (exact 32 hex chars / 16B
or 64 hex chars), AUTH_SECRET entropy, SITE_URL HTTPS, DB_CONNECTION_URI credentials
& remote SSL, REDIS_URL credentials & TLS, HTTPS_ENABLED, and cross-key reuse.
"""
import argparse
import ipaddress
import json
from urllib.parse import unquote, urlparse
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "db", "postgres", "redis", "infisical-db", "infisical-redis"}
STRONG_SSLMODES = {"require", "verify-ca", "verify-full"}
WEAK_SECRETS = {"", "6c1fe4e407b8911c104518103505b218", "5lrMXKKWCVocS/uerPsl7V+TX/aaUaI7iDkgl3tSmLE=", "secret", "password", "changeme", "infisical"}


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
    return not v or v in WEAK_SECRETS or v.lower() in {w.lower() for w in WEAK_SECRETS} or len(v) < min_len or len(set(v)) < 6


def audit_env(env: dict) -> list:
    findings = []

    def add(rule_id, severity, key, message, remediation):
        findings.append({"rule_id": rule_id, "severity": severity, "key": key, "message": message, "remediation": remediation})

    enc_key = env.get("ENCRYPTION_KEY", "").strip()
    if not re.fullmatch(r"[0-9a-fA-F]{32}|[0-9a-fA-F]{64}", enc_key) or is_weak_secret(enc_key, 32):
        add("INFISICAL-001", "CRITICAL", "ENCRYPTION_KEY",
            "ENCRYPTION_KEY 缺失、非 32/64 位十六进制或命中官方示例默认密钥，将危及全部托管机密。",
            "运行 `openssl rand -hex 16`（或 32）生成独立高熵 ENCRYPTION_KEY。")

    auth_sec = env.get("AUTH_SECRET", "").strip()
    if is_weak_secret(auth_sec, 32):
        add("INFISICAL-002", "CRITICAL", "AUTH_SECRET",
            "AUTH_SECRET 缺失、过弱或命中官方示例值，JWT 与会话面临伪造风险。",
            "运行 `openssl rand -base64 32` 生成独立 AUTH_SECRET。")

    if env.get("NODE_ENV", "").lower() != "production":
        add("INFISICAL-003", "HIGH", "NODE_ENV",
            f"NODE_ENV 当前为 '{env.get('NODE_ENV', '')}'，未锁定为 production。",
            "设置 NODE_ENV=production。")

    site_url = env.get("SITE_URL", "").strip()
    if not site_url:
        add("INFISICAL-004", "HIGH", "SITE_URL", "未配置 SITE_URL。", "配置 https:// 开头的生产域名。")
    else:
        try:
            p = urlparse(site_url)
            if p.scheme.lower() != "https" and (p.hostname or "").lower() not in LOCAL_HOSTS:
                add("INFISICAL-004", "CRITICAL", "SITE_URL",
                    f"密钥管理系统公网 SITE_URL ({site_url}) 未使用 HTTPS。",
                    "强制通过 TLS 反向代理提供服务并设为 https://。")
        except ValueError:
            add("INFISICAL-004", "HIGH", "SITE_URL", "SITE_URL 格式非法。", "检查 SITE_URL 语法。")

    db_uri = env.get("DB_CONNECTION_URI", "").strip()
    db_pw = ""
    if not db_uri:
        add("INFISICAL-005", "CRITICAL", "DB_CONNECTION_URI", "缺失 DB_CONNECTION_URI。", "配置 PostgreSQL 连接串。")
    else:
        try:
            p = urlparse(db_uri)
            host = (p.hostname or "").lower()
            db_pw = unquote(p.password or "") or ""
            if is_weak_secret(db_pw, 16):
                add("INFISICAL-006", "CRITICAL", "DB_CONNECTION_URI", "数据库密码缺失或强度不足。", "更换 >= 16 位高熵 PostgreSQL 密码。")
            qs = parse_qs(p.query)
            sslmode = (qs.get("sslmode", [""])[0] or env.get("PGSSLMODE", "")).lower()
            if host and host not in LOCAL_HOSTS and sslmode not in STRONG_SSLMODES:
                add("INFISICAL-007", "HIGH", "DB_CONNECTION_URI",
                    f"远程数据库主机 '{host}' 未强制强 TLS（sslmode='{sslmode or 'unset'}'）。",
                    "追加 ?sslmode=verify-full。")
        except ValueError:
            add("INFISICAL-005", "CRITICAL", "DB_CONNECTION_URI", "DB_CONNECTION_URI 格式非法。", "检查连接串语法。")

    redis_url = env.get("REDIS_URL", "").strip()
    redis_pw = ""
    if redis_url:
        try:
            rp = urlparse(redis_url)
            rhost = (rp.hostname or "").lower()
            redis_pw = unquote(rp.password or "") or ""
            if is_weak_secret(redis_pw, 16):
                add("INFISICAL-008", "HIGH", "REDIS_URL", "REDIS_URL 密码缺失或过弱。", "配置 >= 16 位强 Redis 密码。")
            if rhost and rhost not in LOCAL_HOSTS and rp.scheme.lower() != "rediss":
                add("INFISICAL-009", "HIGH", "REDIS_URL", f"远程 Redis 主机 '{rhost}' 未使用 TLS (rediss://)。", "切换为 rediss://。")
        except ValueError:
            add("INFISICAL-008", "HIGH", "REDIS_URL", "REDIS_URL 格式非法。", "检查语法。")

    if env.get("HTTPS_ENABLED", "true").lower() in ("false", "0"):
        add("INFISICAL-010", "HIGH", "HTTPS_ENABLED", "显式关闭了 HTTPS_ENABLED=false，安全 Cookie 标记将被降级。", "设置 HTTPS_ENABLED=true。")

    secrets = {"ENCRYPTION_KEY": enc_key, "AUTH_SECRET": auth_sec, "DB_CONNECTION_URI.password": db_pw, "REDIS_URL.password": redis_pw}
    seen = {}
    for k, v in secrets.items():
        if not v:
            continue
        if v in seen:
            add("INFISICAL-011", "HIGH", k, f"密钥 {k} 与 {seen[v]} 复用同一机密值。", f"为 {k} 单独轮换高熵密钥。")
        else:
            seen[v] = k

    return findings


def run_self_test():
    bad = parse_env_text("""
NODE_ENV=development
ENCRYPTION_KEY=6c1fe4e407b8911c104518103505b218
AUTH_SECRET=5lrMXKKWCVocS/uerPsl7V+TX/aaUaI7iDkgl3tSmLE=
SITE_URL=http://secrets.example.com
HTTPS_ENABLED=false
DB_CONNECTION_URI=postgres://infisical:infisical@db.remote.internal:5432/infisical
REDIS_URL=redis://:infisical@redis.remote.internal:6379
""")
    ids = {f["rule_id"] for f in audit_env(bad)}
    for i in range(1, 12):
        rid = f"INFISICAL-{i:03d}"
        if i == 5:
            continue
        assert rid in ids, f"Missing {rid}, got {ids}"

    ok = parse_env_text("""
NODE_ENV=production
ENCRYPTION_KEY=9f8e7d6c5b4a39281706f5e4d3c2b1a0
AUTH_SECRET=InfisicalAuth_8a7b6c5d4e3f2a1b0c9d8e7f6a5b4c3d
SITE_URL=https://secrets.prod.example.com
HTTPS_ENABLED=true
DB_CONNECTION_URI=postgres://infisical:InfisicalDb_1f2e3d4c5b6a7988@[::1]:5432/infisical
REDIS_URL=rediss://:InfisicalRedis_4c5d6e7f8a9b0c1d@redis.prod.internal:6379
""")
    assert audit_env(ok) == [], f"Expected 0 findings, got {audit_env(ok)}"
    parsed_edge = parse_env_text('A=abc#123 # real comment\nB="val#456" # trailing\nC="esc\\"quote"')
    assert parsed_edge["A"] == "abc#123" and parsed_edge["B"] == "val#456" and parsed_edge["C"] == 'esc"quote', parsed_edge
    print("PASS: Infisical .env auditor self-test passed (insecure=10 rules, hardened=0).")


def main():
    ap = argparse.ArgumentParser(description="Infisical Secrets Manager .env Security Auditor")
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
