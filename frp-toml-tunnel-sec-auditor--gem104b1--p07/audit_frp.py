#!/usr/bin/env python3
"""frp (frps.toml / frpc.toml) Tunnel Security Auditor (Batch 104 P07)."""
import argparse
import json
import sys
import tomllib
from pathlib import Path

WEAK_SECRETS = {"123456", "12345678", "admin", "password", "token", "changeme", "frp", "secret", "test"}
SENSITIVE_PORTS = {22: "SSH", 3306: "MySQL", 5432: "PostgreSQL", 6379: "Redis", 27017: "MongoDB", 3389: "RDP", 2375: "Docker Daemon"}


def audit_frp(text: str) -> dict:
    findings = []

    def add(rid, sev, path, msg, fix):
        findings.append({"rule_id": rid, "severity": sev, "path": path, "message": msg, "remediation": fix})

    try:
        cfg = tomllib.loads(text)
    except Exception as e:
        add("FRP-000", "HIGH", "root", f"TOML 语法解析失败: {e}", "修复 TOML 语法错误（frp v0.52+ 推荐使用 TOML 格式）。")
        return {"tool": "frp-toml-tunnel-sec-auditor", "score": 0, "findings_count": 1, "findings": findings}

    # Detect server vs client hints
    is_server = "bindPort" in cfg or "vhostHTTPPort" in cfg or "allowPorts" in cfg
    auth = cfg.get("auth", {}) if isinstance(cfg.get("auth"), dict) else {}
    method = str(auth.get("method", "token")).lower()
    token = str(auth.get("token", ""))

    # FRP-001: auth.token missing or weak
    if method == "token":
        if not token:
            add("FRP-001", "CRITICAL", "auth.token", "未配置 auth.token，任何客户端可免认证接入 frps 或劫持端口映射。", "生成 >=32 位随机高熵 auth.token 或启用 OIDC 认证。")
        elif token.lower() in WEAK_SECRETS or len(token) < 20 or len(set(token)) < 8:
            add("FRP-001", "CRITICAL", "auth.token", "auth.token 过短或为弱口令，易遭暴力猜解。", "替换为 >=32 字符随机密钥。")

    # FRP-002: transport.tls.force (server) or transport.tls.enable (client)
    transport = cfg.get("transport", {}) if isinstance(cfg.get("transport"), dict) else {}
    tls = transport.get("tls", {}) if isinstance(transport.get("tls"), dict) else {}
    if is_server:
        if tls.get("force") is not True:
            add("FRP-002", "HIGH", "transport.tls.force", "frps 未开启 transport.tls.force=true，允许客户端降级为明文隧道。", "设置 transport.tls.force = true 并配置证书。")
    else:
        if tls.get("enable") is False:
            add("FRP-002", "HIGH", "transport.tls.enable", "frpc 显式禁用了 TLS 传输加密。", "移除或设置 transport.tls.enable = true。")

    # FRP-003: webServer (Dashboard/Admin) exposure & default creds
    ws = cfg.get("webServer", {}) if isinstance(cfg.get("webServer"), dict) else {}
    if ws:
        addr = str(ws.get("addr", "127.0.0.1"))
        if addr in ("0.0.0.0", "::", ""):
            add("FRP-003", "HIGH", "webServer.addr", f"管理面板 webServer.addr={addr or 'all'} 暴露到公网/全网卡。", "改为 127.0.0.1 并通过带认证的反向代理访问。")
        u, p = str(ws.get("user", "")), str(ws.get("password", ""))
        if not u or not p or p.lower() in WEAK_SECRETS or len(p) < 12:
            add("FRP-004", "CRITICAL", "webServer.password", "管理面板缺少强密码认证或使用弱口令/默认凭据。", "设置强用户名与 >=16 位随机密码。")
        ws_tls = ws.get("tls")
        has_ws_tls = isinstance(ws_tls, dict) and bool(ws_tls.get("certFile")) and bool(ws_tls.get("keyFile"))
        if addr not in ("127.0.0.1", "::1", "localhost") and not has_ws_tls:
            add("FRP-005", "MEDIUM", "webServer.tls", "管理面板监听非回环地址且未配置有效 TLS 证书 (certFile/keyFile)，Basic Auth 凭据可能明文传输。", "配置 webServer.tls 证书或仅绑定 127.0.0.1。")

    # FRP-006: allowPorts missing on server
    if is_server and "allowPorts" not in cfg:
        add("FRP-006", "MEDIUM", "allowPorts", "frps 未限制 allowPorts 端口范围，客户端可抢占任意高危宿主机端口。", "配置 allowPorts 白名单区间。")

    # FRP-007: Cleartext vhostHTTPPort without HTTPS
    if cfg.get("vhostHTTPPort") and not cfg.get("vhostHTTPSPort"):
        add("FRP-007", "MEDIUM", "vhostHTTPPort", "仅开启明文 vhostHTTPPort 而未配置 vhostHTTPSPort。", "启用 HTTPS 虚拟主机端口并在上游强制跳转 HTTPS。")

    # FRP-008: Proxies exposing sensitive internal services via plain tcp
    proxies = cfg.get("proxies", [])
    if isinstance(proxies, list):
        for idx, px in enumerate(proxies):
            if not isinstance(px, dict):
                continue
            ptype = str(px.get("type", "tcp")).lower()
            lport = px.get("localPort")
            rport = px.get("remotePort")
            name = px.get("name", f"proxy[{idx}]")
            if ptype == "tcp" and (lport in SENSITIVE_PORTS or rport in SENSITIVE_PORTS):
                svc = SENSITIVE_PORTS.get(lport) or SENSITIVE_PORTS.get(rport)
                add("FRP-008", "HIGH", f"proxies[{name}]", f"高危服务 {svc} (localPort={lport}/remotePort={rport}) 通过裸 TCP 直接暴露公网。", "改用 stcp / xtcp 加密点对点访问或叠加双向 TLS/VPN。")
            if ptype == "http" and not px.get("httpPassword"):
                add("FRP-009", "MEDIUM", f"proxies[{name}]", f"HTTP 代理 '{name}' 未配置基础访问控制。", "启用 httpUser/httpPassword 或在反向代理前置 OIDC 认证。")

    # FRP-010: log.level trace/debug
    log_cfg = cfg.get("log", {}) if isinstance(cfg.get("log"), dict) else {}
    if str(log_cfg.get("level", "")).lower() in ("trace", "debug"):
        add("FRP-010", "LOW", "log.level", "日志级别为 debug/trace，可能记录敏感流量元数据。", "生产环境设为 info 或 warn。")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"tool": "frp-toml-tunnel-sec-auditor", "score": score, "findings_count": len(findings), "findings": findings}


def self_test():
    bad_server = """
    bindPort = 7000
    vhostHTTPPort = 80
    [auth]
    method = "token"
    token = "123456"
    [webServer]
    addr = "0.0.0.0"
    port = 7500
    user = "admin"
    password = "password"
    [log]
    level = "debug"
    [[proxies]]
    name = "redis-expose"
    type = "tcp"
    localIP = "127.0.0.1"
    localPort = 6379
    remotePort = 6379
    """
    r1 = audit_frp(bad_server)
    ids = {f["rule_id"] for f in r1["findings"]}
    for must in ("FRP-001", "FRP-002", "FRP-003", "FRP-004", "FRP-005", "FRP-006", "FRP-007", "FRP-008", "FRP-010"):
        assert must in ids, f"Missing {must}"

    good_server = """
    bindPort = 7000
    vhostHTTPPort = 80
    vhostHTTPSPort = 443
    allowPorts = [{ start = 10000, end = 10100 }]
    [auth]
    method = "token"
    token = "K9x#mP2vL8qR5wZ1nB4tY7jC0fH6dS3a!"
    [transport.tls]
    force = true
    [webServer]
    addr = "127.0.0.1"
    port = 7500
    user = "frp_ops"
    password = "Sup3rStr0ng#DashPassword99"
    [webServer.tls]
    certFile = "/etc/frp/server.crt"
    keyFile = "/etc/frp/server.key"
    [log]
    level = "info"
    """
    r2 = audit_frp(good_server)
    assert r2["findings_count"] == 0 and r2["score"] == 100, f"Unexpected: {r2}"
    print(f"FRP SELF-TEST PASS: insecure_findings={r1['findings_count']}, secure_score={r2['score']}")


def main():
    ap = argparse.ArgumentParser(description="frp TOML Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide a frps.toml/frpc.toml path or --self-test")
    res = audit_frp(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else f"Score: {res['score']}/100 ({res['findings_count']} findings)")


if __name__ == "__main__":
    main()
