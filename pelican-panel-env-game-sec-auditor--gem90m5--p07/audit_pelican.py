#!/usr/bin/env python3
"""Pelican / Pterodactyl Game Panel .env Security Auditor (P07, gem90m5)."""
import argparse
import base64
import json
import sys

WEAK_PASSWORDS = {"", "password", "pelican", "pterodactyl", "root", "admin", "changeme", "123456", "secret"}


def parse_env(text):
    env = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        v = v.strip()
        if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
            v = v[1:-1]
        else:
            if " #" in v:
                v = v.split(" #", 1)[0].strip()
        env[k.strip().upper()] = v
    return env


def audit_pelican(text):
    e = parse_env(text)
    findings = []

    def add(rid, sev, msg, rec):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": rec})

    if e.get("APP_DEBUG", "false").lower() == "true":
        add("PEL-01", "CRITICAL", "APP_DEBUG=true 在生产面板开启调试模式，异常栈将泄露环境变量与数据库密钥。",
            "立即设置 APP_DEBUG=false。")

    if e.get("APP_ENV", "production").lower() != "production":
        add("PEL-02", "HIGH", f"APP_ENV={e.get('APP_ENV')} 非 production 环境。",
            "生产部署必须设置 APP_ENV=production。")

    app_url = e.get("APP_URL", "")
    if not app_url.lower().startswith("https://"):
        add("PEL-03", "HIGH", f"APP_URL 未使用 HTTPS（当前：{app_url or '空'}），面板 Cookie 与 Wings 令牌易被窃听。",
            "配置有效 TLS 证书并将 APP_URL 设为 https:// 域名。")

    app_key = e.get("APP_KEY", "")
    valid_key = False
    if app_key.startswith("base64:"):
        try:
            raw = base64.b64decode(app_key[7:], validate=True)
            valid_key = len(raw) >= 32
        except Exception:
            valid_key = False
    elif len(app_key) >= 32 and app_key.lower() not in WEAK_PASSWORDS:
        valid_key = True
    if not valid_key:
        add("PEL-04", "CRITICAL", "APP_KEY 缺失、格式非法或熵不足 256-bit，Laravel 加密与会话签名不安全。",
            "运行 php artisan key:generate --force 生成 32 字节 base64 密钥。")

    if e.get("SESSION_SECURE_COOKIE", "false").lower() != "true":
        add("PEL-05", "HIGH", "SESSION_SECURE_COOKIE 未设为 true，会话 Cookie 可能经明文 HTTP 泄露。",
            "设置 SESSION_SECURE_COOKIE=true。")

    db_pass = e.get("DB_PASSWORD", "")
    if e.get("DB_CONNECTION", "mysql").lower() != "sqlite" and (db_pass.lower() in WEAK_PASSWORDS or len(db_pass) < 12):
        add("PEL-06", "CRITICAL", "DB_PASSWORD 过弱或为空。",
            "使用至少 16 位高熵随机数据库密码。")

    if any(e.get(dk, "").lower() == "redis" for dk in ("CACHE_DRIVER", "QUEUE_CONNECTION", "SESSION_DRIVER")):
        rp = e.get("REDIS_PASSWORD", "null")
        if rp.lower() in ("null", "none", "") or len(rp) < 12:
            add("PEL-07", "MEDIUM", "启用了 Redis 驱动但 REDIS_PASSWORD 为空或过弱。",
                "为 Redis 启用 requirepass 并配置强口令。")

    if e.get("HASHIDS_SALT", "") in ("", "e3b0c44298fc1c149afbf4c8996fb924", "changeme"):
        add("PEL-08", "LOW", "HASHIDS_SALT 使用默认值或未设置，服务器短 ID 易被枚举猜测。",
            "设置 24+ 字符随机 HASHIDS_SALT。")

    w = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(w[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def self_test():
    vuln = """
    APP_ENV=local
    APP_DEBUG=true
    APP_URL=http://panel.example.com
    APP_KEY=base64:c2hvcnQ=
    SESSION_SECURE_COOKIE=false
    DB_CONNECTION=mysql
    DB_PASSWORD=pelican
    CACHE_DRIVER=redis
    REDIS_PASSWORD=null
    HASHIDS_SALT=changeme
    """
    rv = audit_pelican(vuln)
    ids = {f["id"] for f in rv["findings"]}
    for req in ("PEL-01", "PEL-02", "PEL-03", "PEL-04", "PEL-05", "PEL-06", "PEL-07", "PEL-08"):
        assert req in ids, f"Missing {req}"
    assert rv["score"] == 0

    good_key = "base64:" + base64.b64encode(b"0123456789abcdef0123456789abcdef").decode()
    safe = f"""
    APP_ENV=production
    APP_DEBUG=false
    APP_URL=https://panel.example.com
    APP_KEY={good_key}
    SESSION_SECURE_COOKIE=true
    DB_CONNECTION=mysql
    DB_PASSWORD=H8!qW4#mZ9@rT2$vN6^kP1
    CACHE_DRIVER=redis
    REDIS_PASSWORD=R4$tY7^uI2*oP9!aS5#dF8
    HASHIDS_SALT=7f9a2c4e8b1d6a3f0e5c9b2d4a8e1f6c
    """
    rs = audit_pelican(safe)
    assert rs["total_findings"] == 0 and rs["score"] == 100, f"Unexpected: {rs}"
    print(f"PELICAN AUDITOR SELF-TEST PASS: vuln_score={rv['score']} ({len(ids)} findings), safe_score={rs['score']}")


def main():
    ap = argparse.ArgumentParser(description="Pelican/Pterodactyl .env security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide .env path or --self-test")
    with open(args.file, encoding="utf-8") as fh:
        res = audit_pelican(fh.read())
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else f"Score: {res['score']}/100 | Findings: {res['total_findings']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)


if __name__ == "__main__":
    main()
