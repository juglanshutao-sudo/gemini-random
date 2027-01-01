#!/usr/bin/env python3
"""Gogs Self-Hosted Git Service app.ini Security Auditor (Batch 101 P06, V3)."""
import argparse, configparser, json, sys
from pathlib import Path
from urllib.parse import urlparse

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}

def audit_gogs_ini(text: str) -> dict:
    cp = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=("#", ";"))
    cp.read_string(text)
    def get(sec, key, default=""):
        return cp.get(sec, key, fallback=default).strip()
    findings = []
    def add(rid, sev, loc, msg, fix):
        findings.append({"rule_id": rid, "severity": sev, "location": loc, "message": msg, "remediation": fix})

    if get("security", "INSTALL_LOCK", "false").lower() != "true":
        add("GOGS-001", "CRITICAL", "security.INSTALL_LOCK", "INSTALL_LOCK 未锁定，任何访问者均可重跑安装向导接管实例。", "设置 [security] INSTALL_LOCK = true。")
    sk = get("security", "SECRET_KEY", "")
    if len(sk) < 16 or len(set(sk)) < 8 or sk.lower() in ("!#@fdegfe23", "changeme", "secret"):
        add("GOGS-002", "CRITICAL", "security.SECRET_KEY", "SECRET_KEY 过短、低熵或为弱默认值。", "生成至少 32 位随机高熵 SECRET_KEY。")
    if get("security", "COOKIE_SECURE", "false").lower() != "true":
        add("GOGS-003", "HIGH", "security.COOKIE_SECURE", "COOKIE_SECURE=false 允许会话 Cookie 在明文 HTTP 下传输。", "在 HTTPS 部署下设置 COOKIE_SECURE = true。")
    if get("service", "DISABLE_REGISTRATION", "false").lower() != "true":
        add("GOGS-004", "HIGH", "service.DISABLE_REGISTRATION", "开放公开注册，私有 Git 服务器可能被未授权人员注册并创建仓库。", "设置 [service] DISABLE_REGISTRATION = true。")
    if get("service", "REQUIRE_SIGNIN_VIEW", "false").lower() != "true":
        add("GOGS-005", "MEDIUM", "service.REQUIRE_SIGNIN_VIEW", "未启用登录可见限制，匿名用户可浏览公开用户列表与探索页。", "内网私有实例建议设置 REQUIRE_SIGNIN_VIEW = true。")
    root_url = get("server", "ROOT_URL", "")
    root_host = (urlparse(root_url).hostname or "").lower()
    if get("server", "PROTOCOL", "http").lower() == "http" and root_host not in LOOPBACK_HOSTS:
        add("GOGS-006", "HIGH", "server.PROTOCOL", "SERVER.PROTOCOL=http 且非本地回环，凭据与代码推送存在明文传输风险。", "启用 TLS（PROTOCOL = https）或置于 HTTPS 反向代理后并设 ROOT_URL 为 https://。")
    if get("server", "DISABLE_SSH", "false").lower() != "true" and get("server", "START_SSH_SERVER", "false").lower() == "true" and get("server", "SSH_LISTEN_HOST", "0.0.0.0") in ("0.0.0.0", "::", "*"):
        add("GOGS-007", "LOW", "server.SSH_LISTEN_HOST", "内置 SSH 服务监听全网卡地址。", "仅在内网网卡监听或通过防火墙限制 22/SSH 端口来源。")
    if get("webhook", "SKIP_TLS_VERIFY", "false").lower() == "true":
        add("GOGS-008", "HIGH", "webhook.SKIP_TLS_VERIFY", "Webhook 跳过 TLS 证书校验，易遭中间人伪造与密钥泄露。", "设置 [webhook] SKIP_TLS_VERIFY = false。")
    if get("service", "ENABLE_REVERSE_PROXY_AUTHENTICATION", "false").lower() == "true":
        if get("security", "REVERSE_PROXY_AUTHENTICATION_USER", "X-WEBAUTH-USER") == "X-WEBAUTH-USER":
            add("GOGS-009", "MEDIUM", "security.REVERSE_PROXY_AUTHENTICATION_USER", "启用了反向代理认证但使用默认头 X-WEBAUTH-USER，若未严格剥离外部请求头易遭身份伪造。", "在反代强制覆写自定义内部认证头并限制仅允许来自反代本机访问。")

    sev_counts = {s: sum(1 for f in findings if f["severity"] == s) for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    score = max(0, 100 - sev_counts["CRITICAL"]*25 - sev_counts["HIGH"]*15 - sev_counts["MEDIUM"]*8 - sev_counts["LOW"]*4)
    return {"score": score, "severity_counts": sev_counts, "findings": findings}

def self_test():
    bad = """
[security]
INSTALL_LOCK = false ; forgot to lock
SECRET_KEY = aaaaaaaaaaaaaaaaaaaa
COOKIE_SECURE = false
[service]
DISABLE_REGISTRATION = false
REQUIRE_SIGNIN_VIEW = false
ENABLE_REVERSE_PROXY_AUTHENTICATION = true
[server]
PROTOCOL = http
ROOT_URL = http://evil-localhost.com/
START_SSH_SERVER = true
SSH_LISTEN_HOST = 0.0.0.0
[webhook]
SKIP_TLS_VERIFY = true
"""
    good = """
[security]
INSTALL_LOCK = true # locked
SECRET_KEY = 4c8f1a9e7b2d6f0a3e5c8b1d4f7a9c2e6b0d3f5a
COOKIE_SECURE = true
[service]
DISABLE_REGISTRATION = true
REQUIRE_SIGNIN_VIEW = true
[server]
PROTOCOL = https
ROOT_URL = https://git.corp.example.com/
[webhook]
SKIP_TLS_VERIFY = false
"""
    rb, rg = audit_gogs_ini(bad), audit_gogs_ini(good)
    assert len(rb["findings"]) == 9 and rb["score"] == 0, rb
    assert len(rg["findings"]) == 0 and rg["score"] == 100, rg
    print(f"GOGS AUDITOR V3 SELF-TEST PASS: bad_findings={len(rb['findings'])}, bad_score={rb['score']}, good_score={rg['score']}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Gogs app.ini Security Auditor")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); sys.exit(0)
    if not args.path:
        ap.print_help(); sys.exit(1)
    try:
        content = Path(args.path).read_text(encoding="utf-8")
    except OSError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
    print(json.dumps(audit_gogs_ini(content), ensure_ascii=False, indent=2))
