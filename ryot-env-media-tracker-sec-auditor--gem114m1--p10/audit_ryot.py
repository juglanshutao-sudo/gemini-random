#!/usr/bin/env python3
"""Ryot self-hosted media tracker .env offline security configuration auditor."""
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


WEAK_SECRETS = {"changeme", "secret", "ryot", "admin", "password", "123456", "token"}

def audit_env(env: dict) -> dict:
    findings = []
    def add(rule, sev, msg, rec):
        findings.append({"rule": rule, "severity": sev, "message": msg, "remediation": rec})

    if env.get("USERS_ALLOW_REGISTRATION", "true").lower() in ("true", "1", "yes"):
        add("RYO-001", "HIGH", "USERS_ALLOW_REGISTRATION 为开启状态，外部访客可随意注册账号。", "完成管理员账号创建后设置 USERS_ALLOW_REGISTRATION=false。")

    if env.get("SERVER_INSECURE_COOKIE", "false").lower() in ("true", "1", "yes"):
        add("RYO-002", "HIGH", "SERVER_INSECURE_COOKIE=true 允许会话 Cookie 在明文 HTTP 下发送。", "HTTPS 部署下设为 SERVER_INSECURE_COOKIE=false。")

    if env.get("SERVER_GRAPHQL_PLAYGROUND_ENABLED", "false").lower() in ("true", "1", "yes"):
        add("RYO-003", "MEDIUM", "SERVER_GRAPHQL_PLAYGROUND_ENABLED=true 在生产环境暴露 GraphQL 内省与调试界面。", "生产环境设为 false。")

    token = env.get("SERVER_ADMIN_ACCESS_TOKEN", "")
    if not token or len(token) < 24 or any(w in token.lower() for w in WEAK_SECRETS) or len(set(token)) < 8:
        add("RYO-004", "HIGH", "SERVER_ADMIN_ACCESS_TOKEN 缺失、过短(<24字符)或为弱口令。", "生成至少 32 字符的高熵随机管理员令牌。")

    jwt_days = env.get("USERS_JWT_VALID_FOR_DAYS", "")
    if jwt_days:
        try:
            d = int(jwt_days)
            if d <= 0 or d > 90:
                add("RYO-005", "MEDIUM", f"USERS_JWT_VALID_FOR_DAYS={d} 超过 90 天，令牌泄露后影响窗口过长。", "建议设为 7–30 天。")
        except ValueError:
            add("RYO-005", "LOW", f"USERS_JWT_VALID_FOR_DAYS 数值无效: {jwt_days}", "配置正整数天数。")

    db_url = env.get("DATABASE_URL", "")
    if db_url:
        u = safe_urlparse(db_url)
        if u and u.scheme.startswith("postgres") and u.hostname not in ("localhost", "127.0.0.1", "::1", None, ""):
            qs = parse_qs(u.query)
            if qs.get("sslmode", [""])[0] not in ("require", "verify-ca", "verify-full"):
                add("RYO-006", "HIGH", f"远程 PostgreSQL ({u.hostname}) 未强制 sslmode=require。", "在 DATABASE_URL 附加 ?sslmode=require。")

    fe_url = env.get("FRONTEND_URL", "")
    if fe_url:
        u = safe_urlparse(fe_url)
        if not u or not u.hostname or (u.scheme != "https" and not (u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1", "::1"))):
            add("RYO-007", "HIGH", f"FRONTEND_URL 使用明文 HTTP ({fe_url})。", "配置 https:// 域名。")

    s3_url = env.get("FILE_STORAGE_S3_URL", "")
    if s3_url:
        u = safe_urlparse(s3_url)
        if not u or not u.hostname or (u.scheme != "https" and not (u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1", "::1"))):
            add("RYO-008", "MEDIUM", f"FILE_STORAGE_S3_URL 使用明文 HTTP ({s3_url})。", "为对象存储端点启用 HTTPS。")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights.get(f["severity"], 5) for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}

def self_test():
    bad = """
USERS_ALLOW_REGISTRATION=true
SERVER_INSECURE_COOKIE=true
SERVER_GRAPHQL_PLAYGROUND_ENABLED=true
SERVER_ADMIN_ACCESS_TOKEN=changeme
USERS_JWT_VALID_FOR_DAYS=365
DATABASE_URL=postgres://ryot:pw@db.example.com:5432/ryot
FRONTEND_URL=http://ryot.example.com
FILE_STORAGE_S3_URL=http://s3.example.com
"""
    r1 = audit_env(parse_dotenv(bad))
    rules = {f["rule"] for f in r1["findings"]}
    assert {"RYO-001", "RYO-002", "RYO-003", "RYO-004", "RYO-005", "RYO-006", "RYO-007", "RYO-008"}.issubset(rules), rules

    good = """
USERS_ALLOW_REGISTRATION=false
SERVER_INSECURE_COOKIE=false
SERVER_GRAPHQL_PLAYGROUND_ENABLED=false
SERVER_ADMIN_ACCESS_TOKEN="X9#mK2vP8!zL4wQ7@nR5yB1cF6jH3dS0"
USERS_JWT_VALID_FOR_DAYS=14
DATABASE_URL=postgres://ryot:Str0ng!@db.example.com:5432/ryot?sslmode=require
FRONTEND_URL=https://ryot.example.com
FILE_STORAGE_S3_URL=https://s3.example.com
"""
    r2 = audit_env(parse_dotenv(good))
    assert r2["total_findings"] == 0 and r2["score"] == 100, r2
    print(f"RYOT_AUDIT_SELFTEST_PASS: bad={r1['total_findings']} (score={r1['score']}), good={r2['total_findings']} (score={r2['score']})")

def main():
    ap = argparse.ArgumentParser(description="Ryot .env security auditor")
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
