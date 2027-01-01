#!/usr/bin/env python3
"""RustDesk Self-Hosted hbbs/hbbr .env & Relay Security Auditor (P06, gem90m5)."""
import argparse
import json
import sys

WEAK_KEYS = {"", "_", "changeme", "default", "rustdesk", "test", "secret", "123456"}


def parse_env(text):
    env = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        env[k.strip().upper()] = v.strip().strip('"').strip("'")
    return env


def audit_rustdesk(text):
    e = parse_env(text)
    findings = []

    def add(rid, sev, msg, rec):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": rec})

    if e.get("ENCRYPTED_ONLY", "0") not in ("1", "true", "TRUE"):
        add("RD-01", "CRITICAL", "ENCRYPTED_ONLY 未开启（未强制 -k _ 密钥校验），任意外部客户端均可盗用中继带宽。",
            "设置 ENCRYPTED_ONLY=1 并在 hbbs/hbbr 启动参数加入 -k _。")

    key = e.get("KEY", "")
    if not key or key.lower() in WEAK_KEYS or len(key) < 24:
        add("RD-02", "HIGH", "静态 KEY 过短或为占位符，存在中继凭据泄露与伪造风险。",
            "使用 RustDesk 生成的 Ed25519 公私钥对（id_ed25519.pub）并妥善保管私钥。")

    api_url = e.get("API_SERVER", "")
    if api_url.lower().startswith("http://"):
        add("RD-03", "HIGH", f"API_SERVER 使用明文 HTTP（{api_url}），登录令牌与地址簿易被窃听。",
            "改用 HTTPS 反向代理并配置 TLS 1.2+ 证书。")

    bind_host = e.get("API_BIND_HOST", "")
    if bind_host == "0.0.0.0":
        add("RD-04", "HIGH", "Web 管理/API 端口（21114）直接监听 0.0.0.0 暴露公网。",
            "仅监听 127.0.0.1 并经由带访问控制的反代或 VPN 访问。")

    if e.get("MUST_LOGIN", "N").upper() not in ("Y", "1", "TRUE"):
        add("RD-05", "MEDIUM", "MUST_LOGIN 未启用，客户端无需账户认证即可发起连接。",
            "在企业自建场景设置 MUST_LOGIN=Y 强制登录鉴权。")

    if e.get("ALLOW_OPEN_REGISTRATION", "false").lower() in ("1", "true", "yes"):
        add("RD-06", "HIGH", "ALLOW_OPEN_REGISTRATION=true 允许互联网任意用户自助注册。",
            "关闭自助注册，改为管理员邀请或 OIDC/LDAP 统一接入。")

    if e.get("ALWAYS_USE_RELAY", "N").upper() == "Y" and not e.get("RELAY_SERVERS") and not e.get("RELAY"):
        add("RD-07", "MEDIUM", "开启了 ALWAYS_USE_RELAY=Y 但未配置 RELAY/RELAY_SERVERS 地址。",
            "明确填写自建 hbbr 域名/IP 到 RELAY 环境变量。")

    db_url = e.get("DB_URL", "").lower()
    if db_url.startswith(("mysql://", "postgres://", "postgresql://")) and not any(tok in db_url for tok in ("ssl-mode=required", "ssl-mode=verify_ca", "ssl-mode=verify_identity", "sslmode=require", "sslmode=verify-ca", "sslmode=verify-full")):
        add("RD-08", "LOW", "数据库连接串未强制启用 TLS。",
            "在 DB_URL 中启用 SSL/TLS 校验参数。")

    w = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(w[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def self_test():
    vuln = """
    ENCRYPTED_ONLY=0
    KEY=rustdesk
    API_SERVER=http://rd.example.com:21114
    API_BIND_HOST=0.0.0.0
    EXPOSE_ADMIN_PORT=true
    MUST_LOGIN=N
    ALLOW_OPEN_REGISTRATION=true
    ALWAYS_USE_RELAY=Y
    """
    rv = audit_rustdesk(vuln)
    ids = {f["id"] for f in rv["findings"]}
    for req in ("RD-01", "RD-02", "RD-03", "RD-04", "RD-05", "RD-06", "RD-07"):
        assert req in ids, f"Missing {req}"
    assert rv["score"] == 0

    safe = """
    ENCRYPTED_ONLY=1
    KEY=9fK2mP8xQ4vL7rT1wN6bC3zH5jD0eA2sG8uY4iO9kM1=
    API_SERVER=https://rd.corp.example.com
    API_BIND_HOST=127.0.0.1
    EXPOSE_ADMIN_PORT=false
    MUST_LOGIN=Y
    ALLOW_OPEN_REGISTRATION=false
    ALWAYS_USE_RELAY=Y
    RELAY=relay.corp.example.com:21117
    """
    rs = audit_rustdesk(safe)
    assert rs["total_findings"] == 0 and rs["score"] == 100, f"Unexpected: {rs}"
    print(f"RUSTDESK AUDITOR SELF-TEST PASS: vuln_score={rv['score']} ({len(ids)} findings), safe_score={rs['score']}")


def main():
    ap = argparse.ArgumentParser(description="RustDesk self-hosted .env security auditor")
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
        res = audit_rustdesk(fh.read())
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Score: {res['score']}/100 | Findings: {res['total_findings']}")
        for f in res["findings"]:
            print(f"  [{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)


if __name__ == "__main__":
    main()
