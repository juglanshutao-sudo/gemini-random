#!/usr/bin/env python3
"""VerneMQ Distributed MQTT Broker vernemq.conf Security Auditor (Batch 101 P07, V3)."""
import argparse, json, sys
from pathlib import Path

WILDCARD_PREFIXES = ("0.0.0.0:", "[::]:", ":::")

def parse_vmq_conf(text: str) -> dict:
    cfg = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        cfg[k.strip()] = v.strip()
    return cfg

def _is_wildcard_bind(val: str) -> bool:
    return any(val.startswith(p) for p in WILDCARD_PREFIXES)

def audit_vernemq_conf(text: str) -> dict:
    cfg = parse_vmq_conf(text)
    findings = []
    def add(rid, sev, key, msg, fix):
        findings.append({"rule_id": rid, "severity": sev, "key": key, "message": msg, "remediation": fix})

    if cfg.get("allow_anonymous", "off").lower() in ("on", "true", "1"):
        add("VMQ-001", "CRITICAL", "allow_anonymous", "启用 allow_anonymous=on，任意匿名设备均可连接并发布/订阅 MQTT 主题。", "关闭 allow_anonymous = off 并启用密码文件或外部认证插件。")
    if any((k.startswith("listener.tcp.") or k.startswith("listener.ws.")) and _is_wildcard_bind(v) for k, v in cfg.items()):
        add("VMQ-002", "HIGH", "listener.tcp.*/ws.*", "明文 MQTT TCP/WS 监听绑定全网卡（0.0.0.0 或 ::），设备凭据与遥测数据明文暴露。", "停用公网明文监听，改用 listener.ssl.* / listener.wss.* 启用 TLS。")
    if any(k.startswith("listener.ssl.") for k in cfg):
        if cfg.get("listener.ssl.require_certificate", "off").lower() != "on":
            add("VMQ-003", "MEDIUM", "listener.ssl.require_certificate", "TLS 监听未开启客户端双向证书校验（mTLS）。", "物联网生产环境建议开启 listener.ssl.require_certificate = on。")
        tls_v = cfg.get("listener.ssl.tls_version", "")
        if any(old in tls_v.lower() for old in ("tlsv1.0", "tlsv1.1", "sslv3")):
            add("VMQ-004", "HIGH", "listener.ssl.tls_version", f"配置了已废弃的旧版 TLS 协议（{tls_v}）。", "升级为 tlsv1.2 或 tlsv1.3。")
    if any(k.startswith("listener.http.") and _is_wildcard_bind(v) for k, v in cfg.items()):
        add("VMQ-005", "HIGH", "listener.http.*", "HTTP 管理/指标接口直接监听全网卡（0.0.0.0 或 ::），易被公网扫描探测集群拓扑与状态。", "绑定至 127.0.0.1 或受控内网 IP。")
    if cfg.get("allow_multiple_sessions", "off").lower() in ("on", "true"):
        add("VMQ-006", "MEDIUM", "allow_multiple_sessions", "允许相同 ClientID 多会话并发连接，易造成会话劫持或消息乱序。", "设置 allow_multiple_sessions = off。")
    if cfg.get("max_client_id_size", ""):
        try:
            if int(cfg["max_client_id_size"]) > 128:
                add("VMQ-007", "LOW", "max_client_id_size", "max_client_id_size 过大，可能增加异常连接内存开销。", "限制 max_client_id_size <= 64。")
        except ValueError:
            pass
    if cfg.get("plugins.vmq_acl", "off").lower() != "on" and cfg.get("plugins.vmq_diversity", "off").lower() != "on":
        add("VMQ-008", "HIGH", "plugins.vmq_acl", "未启用主题级 ACL 插件（vmq_acl 或 vmq_diversity），已认证客户端可跨租户订阅任意主题。", "启用 plugins.vmq_acl = on 并配置最小权限主题白名单。")

    sev_counts = {s: sum(1 for f in findings if f["severity"] == s) for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    score = max(0, 100 - sev_counts["CRITICAL"]*25 - sev_counts["HIGH"]*15 - sev_counts["MEDIUM"]*8 - sev_counts["LOW"]*4)
    return {"score": score, "severity_counts": sev_counts, "findings": findings}

def self_test():
    bad = """
allow_anonymous = on
listener.ws.default = [::]:8080
listener.ssl.default = 0.0.0.0:8883
listener.ssl.require_certificate = off
listener.ssl.tls_version = tlsv1.1
listener.http.admin = [::]:8888
allow_multiple_sessions = on
max_client_id_size = 256
plugins.vmq_acl = off
"""
    good = """
allow_anonymous = off
listener.ssl.default = 0.0.0.0:8883
listener.ssl.require_certificate = on
listener.ssl.tls_version = tlsv1.3
listener.http.metrics = 127.0.0.1:8888
allow_multiple_sessions = off
max_client_id_size = 64
plugins.vmq_acl = on
"""
    rb, rg = audit_vernemq_conf(bad), audit_vernemq_conf(good)
    assert len(rb["findings"]) == 8 and rb["score"] == 0, rb
    assert len(rg["findings"]) == 0 and rg["score"] == 100, rg
    print(f"VERNEMQ AUDITOR V3 SELF-TEST PASS: bad_findings={len(rb['findings'])}, bad_score={rb['score']}, good_score={rg['score']}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="VerneMQ vernemq.conf Security Auditor")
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
    print(json.dumps(audit_vernemq_conf(content), ensure_ascii=False, indent=2))
