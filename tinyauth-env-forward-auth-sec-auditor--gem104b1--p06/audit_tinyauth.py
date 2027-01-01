#!/usr/bin/env python3
"""Tinyauth Forward-Auth .env Security Auditor (Batch 104 P06)."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse

PLACEHOLDERS = {"secret", "changeme", "password", "12345678", "tinyauth", "default", "replace_me", "test"}


def parse_dotenv(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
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
        if len(v) >= 2 and v[0] in ("'", '"'):
            q = v[0]
            out, i = [], 1
            while i < len(v):
                if v[i] == "\\" and q == '"' and i + 1 < len(v):
                    out.append(v[i + 1]); i += 2; continue
                if v[i] == q:
                    break
                out.append(v[i]); i += 1
            v = "".join(out)
        elif " #" in v:
            v = v.split(" #", 1)[0].rstrip()
        env[k] = v
    return env


def is_falsey(val: str) -> bool:
    return val.strip().lower() in {"0", "false", "no", "off"}


def is_truthy(val: str) -> bool:
    return val.strip().lower() in {"1", "true", "yes", "on"}


def audit_tinyauth(text: str) -> dict:
    env = parse_dotenv(text)
    findings = []

    def add(rid, sev, key, msg, fix):
        findings.append({"rule_id": rid, "severity": sev, "key": key, "message": msg, "remediation": fix})

    # TA-001: SECRET / SECRET_FILE
    sec = env.get("SECRET", "")
    sec_file = env.get("SECRET_FILE", "")
    if not sec and not sec_file:
        add("TA-001", "CRITICAL", "SECRET", "未配置 SECRET 或 SECRET_FILE，会话签名密钥缺失。", "使用 openssl rand -base64 32 生成 >=32 字节密钥或通过 SECRET_FILE 注入。")
    elif sec and (sec.lower() in PLACEHOLDERS or len(sec) < 32 or len(set(sec)) < 10):
        add("TA-001", "CRITICAL", "SECRET", "SECRET 长度不足 32 字符、低熵或为占位符，易被离线伪造 Forward-Auth Cookie。", "替换为至少 32 字符高熵随机密钥。")

    # TA-002: APP_URL HTTPS
    app_url = env.get("APP_URL", "")
    if not app_url:
        add("TA-002", "HIGH", "APP_URL", "APP_URL 未配置，Traefik/Caddy Forward-Auth 重定向域可能不一致。", "配置 https://auth.example.com。")
    else:
        try:
            u = urlparse(app_url)
            if u.scheme != "https":
                add("TA-002", "CRITICAL", "APP_URL", f"APP_URL 使用非 HTTPS 协议 ({u.scheme or 'missing'})，登录凭证与认证 Cookie 存在明文劫持风险。", "改用 https:// 协议。")
        except ValueError:
            add("TA-002", "HIGH", "APP_URL", "APP_URL 格式非法。", "修正为标准 HTTPS URL。")

    # TA-003: COOKIE_SECURE
    if is_falsey(env.get("COOKIE_SECURE", "")):
        add("TA-003", "CRITICAL", "COOKIE_SECURE", "COOKIE_SECURE=false 允许认证 Cookie 通过明文 HTTP 发送。", "生产环境设为 COOKIE_SECURE=true。")

    # TA-004: USERS format (bcrypt hash vs plaintext)
    users = env.get("USERS", "")
    if users:
        for entry in [e.strip() for e in users.split(",") if e.strip()]:
            if ":" not in entry:
                add("TA-004", "HIGH", "USERS", f"USERS 条目 '{entry[:16]}' 格式无效。", "使用 user:bcrypt_hash 格式（可通过 tinyauth user create 生成）。")
            else:
                uname, hval = entry.split(":", 1)
                norm_h = hval.replace("$$", "$") if "$$" in hval else hval
                if not re.match(r"^\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}$", norm_h):
                    add("TA-004", "CRITICAL", "USERS", f"用户 '{uname}' 密码未使用标准 bcrypt 哈希（可能为明文或弱摘要）。", "使用 bcrypt ($2a$/$2b$) 哈希并注意 Docker Compose 中 $$ 转义。")

    # TA-005: OAUTH_WHITELIST missing when OAuth providers configured
    has_oauth = any(k.endswith("_CLIENT_ID") and env.get(k) for k in env)
    wl = env.get("OAUTH_WHITELIST", "").strip()
    wl_items = [x.strip() for x in wl.split(",") if x.strip()]
    if has_oauth and (not wl_items or any("*" in x for x in wl_items)):
        add("TA-005", "CRITICAL", "OAUTH_WHITELIST", "已启用 OAuth 登录但未配置严格的 OAUTH_WHITELIST（或含通配符 *），任何外部账号均可通过 Forward-Auth。", "显式列出允许登录的邮箱白名单（逗号分隔）。")

    # TA-006: GENERIC_SKIP_SSL
    if is_truthy(env.get("GENERIC_SKIP_SSL", "")):
        add("TA-006", "CRITICAL", "GENERIC_SKIP_SSL", "GENERIC_SKIP_SSL=true 禁用 OIDC/OAuth 端点 TLS 证书验证。", "设为 false 并配置可信 CA。")

    # TA-007: SESSION_EXPIRY > 7 days (604800s)
    exp = env.get("SESSION_EXPIRY", "").strip()
    if exp.isdigit() and int(exp) > 604800:
        add("TA-007", "MEDIUM", "SESSION_EXPIRY", f"SESSION_EXPIRY={exp}s 超过 7 天，Cookie 泄漏窗口过大。", "建议设为 86400（24小时）或更短。")

    # TA-008: LOGIN_MAX_RETRIES disabled or too high
    retries = env.get("LOGIN_MAX_RETRIES", "").strip()
    if retries.isdigit() and (int(retries) == 0 or int(retries) > 10):
        add("TA-008", "HIGH", "LOGIN_MAX_RETRIES", f"LOGIN_MAX_RETRIES={retries} 禁用或过宽，缺乏暴力破解防护。", "设为 3–5 次。")

    # TA-009: DISABLE_CONTINUE
    if is_truthy(env.get("DISABLE_CONTINUE", "")):
        add("TA-009", "LOW", "DISABLE_CONTINUE", "DISABLE_CONTINUE=true 跳过二次确认页，需防范开放重定向链。", "如非必要保持 false 并限制受信任域名。")

    # TA-010: LOG_LEVEL debug
    if env.get("LOG_LEVEL", "").strip().lower() in ("debug", "trace"):
        add("TA-010", "LOW", "LOG_LEVEL", "LOG_LEVEL 处于 debug/trace 级别，可能暴露认证头细节。", "生产环境设为 info 或 warn。")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"tool": "tinyauth-env-forward-auth-sec-auditor", "score": score, "findings_count": len(findings), "findings": findings}


def self_test():
    bad = """
    SECRET=changeme
    APP_URL=http://auth.local
    COOKIE_SECURE=false
    USERS=admin:plaintext123
    GITHUB_CLIENT_ID=gh_client_123
    OAUTH_WHITELIST=*
    GENERIC_SKIP_SSL=true
    SESSION_EXPIRY=2592000
    LOGIN_MAX_RETRIES=0
    LOG_LEVEL=debug
    """
    r1 = audit_tinyauth(bad)
    ids = {f["rule_id"] for f in r1["findings"]}
    for must in ("TA-001", "TA-002", "TA-003", "TA-004", "TA-005", "TA-006", "TA-007", "TA-008", "TA-010"):
        assert must in ids, f"Missing {must}"

    good_hash = "$2a$10$" + "A" * 53
    good = f"""
    SECRET="x9K#vM2pL7qR4wZ8nB3tY6jC1fH5dS0aQ!"
    APP_URL="https://auth.corp.example"
    COOKIE_SECURE=true
    USERS="admin:{good_hash}"
    GITHUB_CLIENT_ID=gh_client_123
    OAUTH_WHITELIST="alice@corp.example,bob@corp.example"
    GENERIC_SKIP_SSL=false
    SESSION_EXPIRY=43200
    LOGIN_MAX_RETRIES=5
    LOG_LEVEL=info
    """
    r2 = audit_tinyauth(good)
    assert r2["findings_count"] == 0 and r2["score"] == 100, f"Unexpected: {r2}"
    print(f"TINYAUTH SELF-TEST PASS: insecure_findings={r1['findings_count']}, secure_score={r2['score']}")


def main():
    ap = argparse.ArgumentParser(description="Tinyauth Forward-Auth .env Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide a .env file path or --self-test")
    res = audit_tinyauth(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else f"Score: {res['score']}/100 ({res['findings_count']} findings)")


if __name__ == "__main__":
    main()
