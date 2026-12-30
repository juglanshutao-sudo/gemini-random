#!/usr/bin/env python3
"""Offline RabbitMQ rabbitmq.conf Security Auditor CLI (rules RMQ-001 to RMQ-006, V3)."""
import argparse, ipaddress, json, re

def parse_sysctl_conf(text: str) -> dict:
    cfg = {}
    for raw in text.splitlines():
        line = re.sub(r"(^|\s)#.*$", "", raw).strip()
        if not line or "=" not in line:
            continue
        k, v = line.split("=", 1)
        cfg[k.strip()] = v.strip()
    return cfg

def is_exposed_listener(val: str) -> bool:
    v = val.strip().lower()
    if v in ("", "none"):
        return False
    if re.fullmatch(r"\d+", v):
        return True
    # Bracketed IPv6 [host]:port
    m = re.match(r"^\[([^\]]+)\]:\d+$", v)
    if m:
        host = m.group(1)
    else:
        host = v.rsplit(":", 1)[0]
    if host in ("localhost",):
        return False
    try:
        return not ipaddress.ip_address(host).is_loopback
    except ValueError:
        return True

def audit_rabbitmq(text: str):
    cfg = parse_sysctl_conf(text)
    findings = []

    # RMQ-001: loopback_users.guest = false OR loopback_users = none
    if cfg.get("loopback_users.guest", "").lower() == "false" or cfg.get("loopback_users", "").lower() == "none":
        findings.append({"rule": "RMQ-001", "severity": "CRITICAL", "msg": "允许远程使用默认 guest 账号登录（loopback_users.guest=false 或 loopback_users=none）。"})

    # RMQ-002: Plaintext AMQP TCP listener exposed on non-loopback
    for k, v in cfg.items():
        if k.startswith("listeners.tcp") and is_exposed_listener(v):
            findings.append({"rule": "RMQ-002", "severity": "HIGH", "msg": f"{k} = {v} 在非回环地址暴露明文 AMQP 端口。"})
            break

    # RMQ-003: Active TLS listener check + peer cert verification
    has_ssl = any(k.startswith("listeners.ssl") and v.lower() not in ("", "none") for k, v in cfg.items())
    if not has_ssl:
        findings.append({"rule": "RMQ-003", "severity": "HIGH", "msg": "未配置有效的 listeners.ssl TLS 监听端口。"})
    else:
        if cfg.get("ssl_options.verify", "").lower() == "verify_none":
            findings.append({"rule": "RMQ-003", "severity": "HIGH", "msg": "ssl_options.verify = verify_none 禁用对端证书校验。"})
        elif cfg.get("ssl_options.fail_if_no_peer_cert", "").lower() == "false":
            findings.append({"rule": "RMQ-003", "severity": "MEDIUM", "msg": "ssl_options.fail_if_no_peer_cert = false 允许无客户端证书连接。"})

    # RMQ-004: Deprecated TLS/SSL versions
    for k, v in cfg.items():
        if k.startswith("ssl_options.versions") and v.lower() in ("tlsv1", "tlsv1.0", "tlsv1.1", "sslv3", "sslv2"):
            findings.append({"rule": "RMQ-004", "severity": "HIGH", "msg": f"{k} = {v} 启用了已弃用的弱 TLS/SSL 协议版本。"})

    # RMQ-005: Hardcoded default_pass
    if "default_pass" in cfg and cfg["default_pass"].lower() not in ("", "none"):
        findings.append({"rule": "RMQ-005", "severity": "MEDIUM", "msg": "配置文件硬编码 default_pass 明文密码，建议使用外部密钥管理。"})

    # RMQ-006: Management HTTP listener exposed on non-loopback (even if management.ssl.port is also set)
    if "management.tcp.port" in cfg and cfg["management.tcp.port"].lower() not in ("", "none"):
        ip = cfg.get("management.tcp.ip", "0.0.0.0").strip().strip("[]")
        exposed = True
        if ip.lower() == "localhost":
            exposed = False
        else:
            try:
                exposed = not ipaddress.ip_address(ip).is_loopback
            except ValueError:
                exposed = True
        if exposed:
            findings.append({"rule": "RMQ-006", "severity": "HIGH", "msg": f"管理控制台 management.tcp.port 在 {ip} 上以明文 HTTP 暴露。"})

    return findings

BAD_SAMPLE = """
loopback_users = none
listeners.tcp.default = [::]:5672
listeners.ssl.default = none
ssl_options.versions.1 = tlsv1.0
default_pass = supersecret123
management.tcp.port = 15672
management.ssl.port = 15671
"""

GOOD_SAMPLE = """
loopback_users.guest = true
listeners.tcp.local = ::1:5672
listeners.ssl.default = 5671
ssl_options.verify = verify_peer
ssl_options.fail_if_no_peer_cert = true
ssl_options.versions.1 = tlsv1.3
ssl_options.versions.2 = tlsv1.2
default_pass = NONE
management.ssl.port = 15671
"""

def main():
    ap = argparse.ArgumentParser(description="Offline RabbitMQ Configuration Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        b = audit_rabbitmq(BAD_SAMPLE)
        g = audit_rabbitmq(GOOD_SAMPLE)
        assert len(b) == 6, f"Expected 6 bad findings, got {len(b)}: {b}"
        assert len(g) == 0, f"Expected 0 good findings, got {g}"
        print(json.dumps({"self_test": "PASS", "bad": len(b), "good": len(g)}))
        return
    if not args.file:
        ap.error("Provide rabbitmq.conf path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        res = audit_rabbitmq(f.read())
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else "\n".join(f"[{r['severity']}] {r['rule']}: {r['msg']}" for r in res) or "PASS: 0 issues found.")

if __name__ == "__main__":
    main()
