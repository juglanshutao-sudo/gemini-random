#!/usr/bin/env python3
"""LiteLLM Proxy Open-Source LLM Gateway .env Production Security Auditor.

Audits LiteLLM Proxy production configurations: LITELLM_MASTER_KEY sk- prefix &
entropy, LITELLM_SALT_KEY, DATABASE_URL credentials & remote SSL, REDIS_PASSWORD
& TLS, LITELLM_SALT_KEY strength for encrypted DB credentials, LITELLM_LOG debug exposure, and reuse.
"""
import argparse
import ipaddress
import json
from urllib.parse import unquote, urlparse
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "db", "postgres", "redis", "litellm-db"}
STRONG_SSLMODES = {"require", "verify-ca", "verify-full"}
WEAK_SECRETS = {"", "sk-1234", "sk-12345678", "sk-litellm", "secret", "password", "changeme", "default"}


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

    mk = env.get("LITELLM_MASTER_KEY", "").strip()
    if not mk.startswith("sk-") or is_weak_secret(mk, 24):
        add("LITELLM-001", "CRITICAL", "LITELLM_MASTER_KEY",
            "LITELLM_MASTER_KEY 缺失、未以 sk- 开头或命中示例弱密钥（如 sk-1234），将导致代理网关完全敞口。",
            "使用 `echo sk-$(openssl rand -hex 24)` 生成高熵主密钥。")

    salt = env.get("LITELLM_SALT_KEY", "").strip()
    if is_weak_secret(salt, 24):
        add("LITELLM-002", "CRITICAL", "LITELLM_SALT_KEY",
            "LITELLM_SALT_KEY 缺失或过弱，存入数据库的上游 LLM API Key 面临加密弱化或迁移失效风险。",
            "生成 >= 24 字符高熵 LITELLM_SALT_KEY 并永久妥善保管。")

    db_url = env.get("DATABASE_URL", "").strip()
    db_pw = ""
    if db_url:
        try:
            p = urlparse(db_url)
            host = (p.hostname or "").lower()
            db_pw = unquote(p.password or "") or ""
            if is_weak_secret(db_pw, 16):
                add("LITELLM-003", "CRITICAL", "DATABASE_URL", "数据库密码缺失或强度不足。", "配置 >= 16 位高熵 PostgreSQL 密码。")
            qs = parse_qs(p.query)
            sslmode = (qs.get("sslmode", [""])[0] or env.get("PGSSLMODE", "")).lower()
            if host and host not in LOCAL_HOSTS and sslmode not in STRONG_SSLMODES:
                add("LITELLM-004", "HIGH", "DATABASE_URL",
                    f"远程 PostgreSQL 主机 '{host}' 未强制强 TLS（sslmode='{sslmode or 'unset'}'）。",
                    "在 DATABASE_URL 末尾追加 ?sslmode=verify-full。")
        except ValueError:
            add("LITELLM-003", "CRITICAL", "DATABASE_URL", "DATABASE_URL 格式非法。", "检查语法。")

    redis_host = extract_host(env.get("REDIS_HOST", ""))
    redis_pw = env.get("REDIS_PASSWORD", "").strip()
    if redis_host:
        if is_weak_secret(redis_pw, 16):
            add("LITELLM-005", "HIGH", "REDIS_PASSWORD", "已启用 Redis 但 REDIS_PASSWORD 缺失或过弱。", "配置 >= 16 位高熵 Redis 密码。")
        if redis_host not in LOCAL_HOSTS and env.get("REDIS_SSL", "false").lower() not in ("true", "1"):
            add("LITELLM-006", "HIGH", "REDIS_SSL", f"远程 Redis 主机 '{redis_host}' 未启用 TLS (REDIS_SSL=true)。", "设置 REDIS_SSL=true。")

    if env.get("LITELLM_LOG", "INFO").upper() == "DEBUG":
        add("LITELLM-007", "HIGH", "LITELLM_LOG",
            "生产环境开启 LITELLM_LOG=DEBUG，可能将用户 Prompt 与上游 Bearer Token 打印至日志。",
            "将 LITELLM_LOG 设为 INFO 或 WARNING。")

    if env.get("UI_PASSWORD", "") and is_weak_secret(env.get("UI_PASSWORD", ""), 16):
        add("LITELLM-008", "CRITICAL", "UI_PASSWORD", "Admin UI 密码过弱。", "配置 >= 16 位强 UI_PASSWORD 或接入 SSO。")

    secrets = {"LITELLM_MASTER_KEY": mk, "LITELLM_SALT_KEY": salt, "DATABASE_URL.password": db_pw, "REDIS_PASSWORD": redis_pw, "UI_PASSWORD": env.get("UI_PASSWORD", "").strip()}
    seen = {}
    for k, v in secrets.items():
        if not v:
            continue
        if v in seen:
            add("LITELLM-009", "HIGH", k, f"密钥 {k} 与 {seen[v]} 复用同一机密值。", f"为 {k} 单独轮换高熵密钥。")
        else:
            seen[v] = k

    return findings


def run_self_test():
    bad = parse_env_text("""
LITELLM_MASTER_KEY=sk-1234
LITELLM_SALT_KEY=sk-1234
DATABASE_URL=postgres://llm:changeme@db.remote.internal:5432/litellm
REDIS_HOST=redis.remote.internal
REDIS_PASSWORD=changeme
REDIS_SSL=false
LITELLM_LOG=DEBUG
UI_PASSWORD=admin
""")
    ids = {f["rule_id"] for f in audit_env(bad)}
    for i in range(1, 10):
        rid = f"LITELLM-{i:03d}"
        assert rid in ids, f"Missing {rid}, got {ids}"

    ok = parse_env_text("""
LITELLM_MASTER_KEY=sk-LiteLLM_9a8b7c6d5e4f3a2b1c0d9e8f
LITELLM_SALT_KEY=LiteSalt_1f2e3d4c5b6a798877665544
DATABASE_URL=postgres://llm:LiteDb_4c5d6e7f8a9b0c1d@[::1]:5432/litellm
REDIS_HOST=::1
REDIS_PASSWORD=LiteRedis_7a6b5c4d3e2f1a0b
LITELLM_LOG=INFO
UI_PASSWORD=LiteUiPass_2b3c4d5e6f7a8b9c
""")
    assert audit_env(ok) == [], f"Expected 0 findings, got {audit_env(ok)}"
    parsed_edge = parse_env_text('A=abc#123 # real comment\nB="val#456" # trailing\nC="esc\\"quote"')
    assert parsed_edge["A"] == "abc#123" and parsed_edge["B"] == "val#456" and parsed_edge["C"] == 'esc"quote', parsed_edge
    print("PASS: LiteLLM Proxy .env auditor self-test passed (insecure=9 rules, hardened=0, bare-IPv6=OK).")


def main():
    ap = argparse.ArgumentParser(description="LiteLLM Proxy .env Security Auditor")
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
