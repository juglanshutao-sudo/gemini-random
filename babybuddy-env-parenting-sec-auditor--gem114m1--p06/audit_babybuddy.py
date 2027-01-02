#!/usr/bin/env python3
"""Baby Buddy .env offline security configuration auditor."""
import argparse, json, sys
from urllib.parse import urlparse, parse_qs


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


WEAK_KEYS = {"changeme", "secret", "django-insecure", "babybuddy", "password", "123456", "default"}

def audit_env(env: dict) -> dict:
    findings = []
    def add(rule, sev, msg, rec):
        findings.append({"rule": rule, "severity": sev, "message": msg, "remediation": rec})

    if env.get("DEBUG", "").lower() in ("true", "1", "yes"):
        add("BB-001", "CRITICAL", "DEBUG=True 已开启，异常堆栈与环境变量可能泄露。", "生产环境设置 DEBUG=False。")

    sk = env.get("SECRET_KEY", "")
    if len(sk) < 32 or any(w in sk.lower() for w in WEAK_KEYS) or len(set(sk)) < 10:
        add("BB-002", "CRITICAL", "SECRET_KEY 缺失、过短(<32字符)或使用默认/弱值。", "使用 django.core.management.utils.get_random_secret_key() 生成高熵密钥。")

    hosts = [h.strip() for h in env.get("ALLOWED_HOSTS", "").split(",") if h.strip()]
    if not hosts or "*" in hosts:
        add("BB-003", "HIGH", "ALLOWED_HOSTS 包含通配符 '*' 或为空，易受 Host Header 注入攻击。", "明确列出生产域名，例如 baby.example.com。")

    csrf = [o.strip() for o in env.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
    if not csrf:
        add("BB-004", "MEDIUM", "未配置 CSRF_TRUSTED_ORIGINS，反向代理 HTTPS 下可能触发 CSRF 校验异常或降级。", "设置 CSRF_TRUSTED_ORIGINS=https://baby.example.com。")
    else:
        for o in csrf:
            u = safe_urlparse(o)
            if not u or not u.hostname or (u.scheme != "https" and not (u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1", "::1"))):
                add("BB-005", "HIGH", f"CSRF_TRUSTED_ORIGINS 包含明文或非法源: {o}", "所有外部源必须使用 https://。")

    for flag, rid in (("SECURE_SSL_REDIRECT", "BB-006"), ("SESSION_COOKIE_SECURE", "BB-007"), ("CSRF_COOKIE_SECURE", "BB-008")):
        if env.get(flag, "false").lower() not in ("true", "1", "yes"):
            add(rid, "MEDIUM", f"{flag} 未开启，Cookie 或会话可能经明文 HTTP 传输。", f"在 HTTPS 部署下设置 {flag}=True。")

    db_url = env.get("DATABASE_URL", "")
    if db_url:
        u = safe_urlparse(db_url)
        if u and u.scheme.startswith("postgres") and u.hostname not in ("localhost", "127.0.0.1", "::1", None, ""):
            qs = parse_qs(u.query)
            if qs.get("sslmode", [""])[0] not in ("require", "verify-ca", "verify-full"):
                add("BB-009", "HIGH", f"远程 PostgreSQL ({u.hostname}) 未强制 sslmode=require。", "在 DATABASE_URL 末尾添加 ?sslmode=require。")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights.get(f["severity"], 5) for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}

def self_test():
    bad = """
DEBUG=True # dev leftover
SECRET_KEY="django-insecure-changeme"
ALLOWED_HOSTS=*
CSRF_TRUSTED_ORIGINS=http://baby.example.com
DATABASE_URL=postgres://user:pass@db.prod.local:5432/babybuddy
"""
    r1 = audit_env(parse_dotenv(bad))
    rules = {f["rule"] for f in r1["findings"]}
    assert {"BB-001", "BB-002", "BB-003", "BB-005", "BB-009"}.issubset(rules), rules

    good = """
DEBUG=False
SECRET_KEY="K9#mP2vQ8!zL4wR7@nT5yB1cF6jH3dS0eU9aI2oW"
ALLOWED_HOSTS=baby.example.com
CSRF_TRUSTED_ORIGINS=https://baby.example.com
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
DATABASE_URL=postgres://bb:Str0ngPass!@db.prod.local:5432/babybuddy?sslmode=require
"""
    r2 = audit_env(parse_dotenv(good))
    assert r2["total_findings"] == 0 and r2["score"] == 100, r2
    print(f"BABYBUDDY_AUDIT_SELFTEST_PASS: bad={r1['total_findings']} (score={r1['score']}), good={r2['total_findings']} (score={r2['score']})")

def main():
    ap = argparse.ArgumentParser(description="Baby Buddy .env security auditor")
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
