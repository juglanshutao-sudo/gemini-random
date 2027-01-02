#!/usr/bin/env python3
"""Wallos .env / Docker environment offline security configuration auditor."""
import argparse, json, sys
from urllib.parse import urlparse


def parse_dotenv(text: str) -> dict:
    env = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key:
            continue
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        else:
            # Strip inline unquoted comment preceded by whitespace
            out = []
            in_q = None
            for idx, ch in enumerate(val):
                if ch in ("'", '"') and (idx == 0 or val[idx-1] != "\\"):
                    in_q = None if in_q == ch else (ch if in_q is None else in_q)
                elif ch == "#" and in_q is None and (idx == 0 or val[idx-1].isspace()):
                    break
                out.append(ch)
            val = "".join(out).strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'" , '"'):
                val = val[1:-1]
        env[key] = val
    return env

def safe_urlparse(url: str):
    try:
        return urlparse(url)
    except ValueError:
        return None


WEAK_TOKENS = {"changeme", "secret", "wallos", "password", "admin", "123456", "test"}

def audit_env(env: dict) -> dict:
    findings = []
    def add(rule, sev, msg, rec):
        findings.append({"rule": rule, "severity": sev, "message": msg, "remediation": rec})

    app_url = env.get("APP_URL", "")
    if app_url:
        u = safe_urlparse(app_url)
        if not u or not u.hostname or (u.scheme != "https" and not (u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1", "::1"))):
            add("WAL-001", "HIGH", f"APP_URL 使用明文 HTTP 或无效地址 ({app_url})。", "通过 HTTPS 反向代理暴露并设置 APP_URL=https://...。")

    if env.get("DEBUG", env.get("APP_DEBUG", "false")).lower() in ("true", "1", "yes"):
        add("WAL-002", "HIGH", "DEBUG/APP_DEBUG 已启用，可能暴露 PHP 错误与路径。", "生产环境设置 DEBUG=false。")

    if env.get("ALLOW_REGISTRATION", "false").lower() in ("true", "1", "yes"):
        add("WAL-003", "HIGH", "ALLOW_REGISTRATION=true 允许任意外部用户注册订阅管理实例。", "个人/家庭自托管实例完成后应关闭 ALLOW_REGISTRATION=false。")

    bind = env.get("WALLOS_BIND_ADDRESS", env.get("BIND_ADDRESS", ""))
    if bind in ("0.0.0.0", "::"):
        add("WAL-004", "MEDIUM", f"监听地址设为 {bind}，容器端口可能直接暴露公网。", "绑定至 127.0.0.1 并由 TLS 反向代理转发。")

    if env.get("OIDC_ENABLED", "false").lower() in ("true", "1", "yes"):
        iss = env.get("OIDC_ISSUER", "")
        u = safe_urlparse(iss)
        if not u or u.scheme != "https":
            add("WAL-005", "CRITICAL", f"OIDC_ENABLED=true 但 OIDC_ISSUER 非 HTTPS ({iss})。", "配置合法的 https:// OIDC 签发者地址。")
        csec = env.get("OIDC_CLIENT_SECRET", "")
        if len(csec) < 16 or any(w in csec.lower() for w in WEAK_TOKENS) or len(set(csec)) < 8:
            add("WAL-006", "HIGH", "OIDC_CLIENT_SECRET 缺失或过弱。", "使用身份提供商签发的高熵 Client Secret。")

    for key in ("API_KEY", "CRON_SECRET", "SMTP_PASSWORD"):
        if key in env and env[key]:
            v = env[key]
            if len(v) < 12 or any(w in v.lower() for w in WEAK_TOKENS) or len(set(v)) < 8:
                add(f"WAL-SEC-{key[:3]}", "HIGH", f"{key} 强度不足（长度<12或为常见弱口令）。", f"更换为至少 16 位高熵随机凭据。")

    if not env.get("TZ"):
        add("WAL-007", "LOW", "未设置 TZ 时区，订阅续费提醒和计费周期可能出现日期偏移。", "显式设置 TZ（如 Asia/Tokyo 或 UTC）。")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights.get(f["severity"], 5) for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}

def self_test():
    bad = """
APP_URL=http://subs.example.com
DEBUG=true
ALLOW_REGISTRATION=true
BIND_ADDRESS=0.0.0.0
OIDC_ENABLED=true
OIDC_ISSUER=http://auth.example.com
OIDC_CLIENT_SECRET=secret
API_KEY=123456
"""
    r1 = audit_env(parse_dotenv(bad))
    rules = {f["rule"] for f in r1["findings"]}
    assert {"WAL-001", "WAL-002", "WAL-003", "WAL-004", "WAL-005", "WAL-006", "WAL-007"}.issubset(rules), rules

    good = """
APP_URL=https://subs.example.com
DEBUG=false
ALLOW_REGISTRATION=false
BIND_ADDRESS=127.0.0.1
OIDC_ENABLED=true
OIDC_ISSUER=https://auth.example.com
OIDC_CLIENT_SECRET="V9x!kP3mQ7@zL2wR8#nT4yB6"
API_KEY="H7j@kL9mN2#pQ5rS8$tU1vW4"
TZ=Asia/Tokyo
"""
    r2 = audit_env(parse_dotenv(good))
    assert r2["total_findings"] == 0 and r2["score"] == 100, r2
    print(f"WALLOS_AUDIT_SELFTEST_PASS: bad={r1['total_findings']} (score={r1['score']}), good={r2['total_findings']} (score={r2['score']})")

def main():
    ap = argparse.ArgumentParser(description="Wallos .env security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test: self_test(); return
    if not args.file: ap.error("Provide .env path or --self-test")
    try:
        with open(args.file, "r", encoding="utf-8") as fh:
            res = audit_env(parse_dotenv(fh.read()))
    except Exception as exc:
        print(f"Error reading {args.file}: {exc}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else f"Score: {res['score']}/100 ({res['total_findings']} findings)")
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]):
        sys.exit(1)

if __name__ == "__main__":
    main()
