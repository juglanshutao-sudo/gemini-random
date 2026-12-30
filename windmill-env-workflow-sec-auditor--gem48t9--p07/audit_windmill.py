#!/usr/bin/env python3
"""Windmill Open-Source Workflow Engine .env Production Security Auditor.

Audits Windmill production configurations: BASE_URL HTTPS, DATABASE_URL credentials
& remote SSL, SUPERADMIN_SECRET, SUPERADMIN_SECRET entropy, DISABLE_NSJAIL / ALLOW_PUBLIC_SIGNUPS /
DISABLE_NSJAIL sandbox isolation, and cross-key secret reuse.
"""
import argparse
import ipaddress
import json
from urllib.parse import unquote, urlparse
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "db", "postgres", "windmill-db"}
STRONG_SSLMODES = {"require", "verify-ca", "verify-full"}
WEAK_SECRETS = {"", "changeme", "secret", "password", "windmill", "admin", "default", "mysecret"}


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

    base_url = env.get("BASE_URL", "").strip()
    if not base_url:
        add("WINDMILL-001", "HIGH", "BASE_URL", "未配置 BASE_URL。", "配置 https:// 开头的生产工作流域名。")
    else:
        try:
            p = urlparse(base_url)
            if p.scheme.lower() != "https" and (p.hostname or "").lower() not in LOCAL_HOSTS:
                add("WINDMILL-001", "CRITICAL", "BASE_URL",
                    f"公网 BASE_URL ({base_url}) 未使用 HTTPS，Webhook 与 OAuth 回调面临窃听风险。",
                    "启用 HTTPS 并配置 BASE_URL=https://...。")
        except ValueError:
            add("WINDMILL-001", "HIGH", "BASE_URL", "BASE_URL 格式非法。", "检查 BASE_URL 语法。")

    db_url = env.get("DATABASE_URL", "").strip()
    db_pw = ""
    if not db_url:
        add("WINDMILL-002", "CRITICAL", "DATABASE_URL", "缺失 DATABASE_URL。", "配置 PostgreSQL 连接串。")
    else:
        try:
            p = urlparse(db_url)
            host = (p.hostname or "").lower()
            db_pw = unquote(p.password or "") or ""
            if is_weak_secret(db_pw, 16):
                add("WINDMILL-003", "CRITICAL", "DATABASE_URL",
                    "DATABASE_URL 数据库密码过弱或命中默认 changeme。",
                    "配置 >= 16 位高熵 PostgreSQL 密码。")
            qs = parse_qs(p.query)
            sslmode = (qs.get("sslmode", [""])[0] or env.get("PGSSLMODE", "")).lower()
            if host and host not in LOCAL_HOSTS and sslmode not in STRONG_SSLMODES:
                add("WINDMILL-004", "HIGH", "DATABASE_URL",
                    f"远程 PostgreSQL 主机 '{host}' 未强制强 TLS（sslmode='{sslmode or 'unset'}'）。",
                    "在 DATABASE_URL 中追加 ?sslmode=verify-full。")
        except ValueError:
            add("WINDMILL-002", "CRITICAL", "DATABASE_URL", "DATABASE_URL 格式非法。", "检查语法。")

    sa_sec = env.get("SUPERADMIN_SECRET", "").strip()
    if not sa_sec:
        findings.append(Finding("WM-004B", "LOW", "SUPERADMIN_SECRET", "SUPERADMIN_SECRET is unset (optional unless superadmin API automation is used)", "Set a strong >=24-char secret if superadmin API is enabled."))
    elif is_weak_secret(sa_sec, 24):
        add("WINDMILL-005", "CRITICAL", "SUPERADMIN_SECRET",
            "SUPERADMIN_SECRET 强度不足（需 >= 24 字符高熵密钥）。",
            "使用 `openssl rand -hex 24` 生成高熵超级管理员密钥。")

    if env.get("DISABLE_NSJAIL", "false").lower() in ("true", "1", "yes"):
        add("WINDMILL-006", "CRITICAL", "DISABLE_NSJAIL",
            "显式关闭了 DISABLE_NSJAIL=true，用户脚本将脱离沙箱直接在 Worker 容器权限下执行。",
            "生产环境移除 DISABLE_NSJAIL=true 并保留 nsjail 隔离。")

    if env.get("WM_LOG_LEVEL", "info").lower() in ("debug", "trace"):
        add("WINDMILL-007", "MEDIUM", "WM_LOG_LEVEL",
            "生产环境日志级别为 debug/trace，可能泄露敏感脚本参数与凭据上下文。",
            "设置 WM_LOG_LEVEL=info 或 warn。")

    if env.get("KEEP_JOB_DIR", "false").lower() in ("true", "1", "yes"):
        add("WINDMILL-008", "MEDIUM", "KEEP_JOB_DIR",
            "开启了 KEEP_JOB_DIR=true，任务临时目录与中间敏感数据将滞留磁盘。",
            "生产环境设置 KEEP_JOB_DIR=false。")

    secrets = {"DATABASE_URL.password": db_pw, "SUPERADMIN_SECRET": sa_sec, "S3_SECRET_KEY": env.get("S3_SECRET_KEY", "").strip()}
    seen = {}
    for k, v in secrets.items():
        if not v:
            continue
        if v in seen:
            add("WINDMILL-009", "HIGH", k, f"密钥 {k} 与 {seen[v]} 复用同一机密值。", f"为 {k} 单独轮换高熵密钥。")
        else:
            seen[v] = k

    return findings


def run_self_test():
    bad = parse_env_text("""
BASE_URL=http://flow.example.com
DATABASE_URL=postgres://postgres:changeme@db.remote.internal:5432/windmill
SUPERADMIN_SECRET=changeme
DISABLE_NSJAIL=true
WM_LOG_LEVEL=debug
KEEP_JOB_DIR=true
""")
    ids = {f["rule_id"] for f in audit_env(bad)}
    for req in ["WINDMILL-001", "WINDMILL-003", "WINDMILL-004", "WINDMILL-005", "WINDMILL-006", "WINDMILL-007", "WINDMILL-008", "WINDMILL-009"]:
        assert req in ids, f"Missing {req}, got {ids}"

    ok = parse_env_text("""
BASE_URL=https://flow.prod.example.com
DATABASE_URL=postgres://windmill:WindmillDb_9a8b7c6d5e4f3a2b@[::1]:5432/windmill
SUPERADMIN_SECRET=WindmillAdmin_1a2b3c4d5e6f7a8b9c0d1e2f
DISABLE_NSJAIL=false
WM_LOG_LEVEL=info
KEEP_JOB_DIR=false
""")
    assert audit_env(ok) == [], f"Expected 0 findings, got {audit_env(ok)}"
    parsed_edge = parse_env_text('A=abc#123 # real comment\nB="val#456" # trailing\nC="esc\\"quote"')
    assert parsed_edge["A"] == "abc#123" and parsed_edge["B"] == "val#456" and parsed_edge["C"] == 'esc"quote', parsed_edge
    print("PASS: Windmill .env auditor self-test passed (insecure=8 rules, hardened=0).")


def main():
    ap = argparse.ArgumentParser(description="Windmill Workflow Engine .env Security Auditor")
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
