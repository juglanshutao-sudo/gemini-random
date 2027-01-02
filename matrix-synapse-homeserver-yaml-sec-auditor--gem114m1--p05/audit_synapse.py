#!/usr/bin/env python3
"""Matrix Synapse homeserver.yaml offline security configuration auditor."""
import argparse, json, re, sys
from urllib.parse import urlparse

try:
    import yaml
except ImportError:
    yaml = None

WEAK_SECRETS = {"changeme", "secret", "password", "test", "example", "synapse", "123456", "default", "replace_me"}

def parse_yaml_safe(text: str) -> dict:
    if yaml is not None:
        data = yaml.safe_load(text)
        return data if isinstance(data, dict) else {}
    # Minimal fallback parser for simple top-level key: value pairs
    out = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or ":" not in s:
            continue
        k, v = s.split(":", 1)
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        else:
            buf, in_q = [], None
            for idx, ch in enumerate(v):
                if ch in ("'", '"') and (idx == 0 or v[idx - 1] != "\\"):
                    in_q = None if in_q == ch else (ch if in_q is None else in_q)
                elif ch == "#" and in_q is None and (idx == 0 or v[idx - 1].isspace()):
                    break
                buf.append(ch)
            v = "".join(buf).strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
                v = v[1:-1]
        if v.lower() in ("true", "yes"): v = True
        elif v.lower() in ("false", "no"): v = False
        out[k.strip()] = v
    return out

def is_weak_secret(val) -> bool:
    if not isinstance(val, str) or len(val.strip()) < 24:
        return True
    low = val.strip().lower()
    if any(w in low for w in WEAK_SECRETS):
        return True
    return len(set(val.strip())) < 8

def audit_config(cfg: dict) -> dict:
    findings = []
    def add(rule, sev, msg, rec):
        findings.append({"rule": rule, "severity": sev, "message": msg, "remediation": rec})

    # 1. Open registration without verification
    if cfg.get("enable_registration") is True:
        if cfg.get("enable_registration_without_verification") is True:
            add("SYN-001", "CRITICAL",
                "enable_registration 与 enable_registration_without_verification 同时开启，允许无验证批量注册。",
                "将 enable_registration_without_verification 设为 false，并启用 registration_requires_token 或 reCAPTCHA/Email 验证。")
        elif not (cfg.get("registration_requires_token") or cfg.get("enable_registration_captcha") or cfg.get("registrations_require_3pid")):
            add("SYN-002", "HIGH",
                "已开启 enable_registration 但未配置 registration_requires_token、captcha 或 3PID 验证。",
                "启用 registration_requires_token: true 或关闭开放注册。")

    # 2. Guest access
    if cfg.get("allow_guest_access") is True:
        add("SYN-003", "MEDIUM",
            "allow_guest_access 已开启，匿名访客可能枚举公开房间或消耗资源。",
            "生产私有服务器建议设为 allow_guest_access: false。")

    # 3. Secret keys strength
    for key_name in ("registration_shared_secret", "macaroon_secret_key", "form_secret"):
        if key_name in cfg and is_weak_secret(cfg.get(key_name)):
            add(f"SYN-SEC-{key_name[:3].upper()}", "HIGH",
                f"{key_name} 过短（<24字符）或包含弱口令/低熵模式。",
                f"使用至少 32 字节加密随机字符串重新生成 {key_name}。")

    # 4. public_baseurl HTTPS check
    pub = cfg.get("public_baseurl")
    if isinstance(pub, str) and pub.strip():
        try:
            u = urlparse(pub.strip())
            if not u.hostname or (u.scheme != "https" and not (u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1", "::1"))):
                add("SYN-004", "HIGH",
                    f"public_baseurl 使用明文 HTTP ({pub})，客户端令牌与会话易遭窃听。",
                    "在反向代理后启用 TLS 并将 public_baseurl 设为 https://。")
        except ValueError:
            add("SYN-004", "MEDIUM", f"public_baseurl 格式无效: {pub}", "配置合法的 https:// 域名。")

    # 5. URL preview SSRF guard
    if cfg.get("url_preview_enabled") is True:
        bl = cfg.get("url_preview_ip_range_blacklist")
        req_cidrs = {"127.0.0.0/8", "10.0.0.0/8", "169.254.0.0/16", "192.168.0.0/16"}
        bl_set = {str(x).strip() for x in bl} if isinstance(bl, list) else set()
        if not req_cidrs.issubset(bl_set):
            add("SYN-005", "HIGH",
                "已开启 url_preview_enabled 但缺少完整的 url_preview_ip_range_blacklist，存在内网 SSRF 风险。",
                "屏蔽 127.0.0.0/8、10.0.0.0/8、169.254.0.0/16、172.16.0.0/12、192.168.0.0/16、::1/128 等内网段。")

    # 6. Listeners binding & TLS
    listeners = cfg.get("listeners")
    if isinstance(listeners, list):
        for idx, l in enumerate(listeners):
            if not isinstance(l, dict): continue
            addrs = l.get("bind_addresses")
            if addrs is None:
                addrs = ["0.0.0.0", "::"]
            elif isinstance(addrs, str):
                addrs = [addrs]
            tls = l.get("tls", False)
            if not tls and any(a in ("0.0.0.0", "::") for a in addrs):
                add("SYN-006", "HIGH",
                    f"listeners[{idx}] 在 {addrs} 上关闭了 TLS (tls: false)，直接暴露明文端口。",
                    "将 bind_addresses 限制为 127.0.0.1 并置于 HTTPS 反向代理后，或开启 TLS。")

    # 7. Database backend check
    db = cfg.get("database")
    if isinstance(db, dict):
        if db.get("name") == "sqlite3":
            add("SYN-007", "MEDIUM",
                "使用 sqlite3 数据库，在高并发联邦或生产环境中易锁库损坏。",
                "生产环境迁移至 PostgreSQL (psycopg2) 并开启 sslmode=require。")
        elif db.get("name") == "psycopg2":
            args = db.get("args", {}) if isinstance(db.get("args"), dict) else {}
            host = str(args.get("host", "localhost"))
            if host not in ("localhost", "127.0.0.1", "::1", "") and not host.startswith("/") and args.get("sslmode") not in ("require", "verify-ca", "verify-full"):
                add("SYN-008", "HIGH",
                    f"远程 PostgreSQL 主机 ({host}) 未强制 sslmode=require/verify-full。",
                    "在 database.args 中配置 sslmode: require 或 verify-full。")

    # 8. Metrics / key server warning
    if cfg.get("suppress_key_server_warning") is True and not cfg.get("trusted_key_servers"):
        add("SYN-009", "LOW",
            "suppress_key_server_warning 为 true 且未显式配置 trusted_key_servers。",
            "显式配置可信密钥服务器并移除警告抑制。")

    weights = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights.get(f["severity"], 5) for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}

def self_test():
    insecure = """
server_name: matrix.example.com
public_baseurl: http://matrix.example.com/
enable_registration: true
enable_registration_without_verification: true
allow_guest_access: true
registration_shared_secret: changeme123
macaroon_secret_key: short
url_preview_enabled: true
listeners:
  - port: 8008
    tls: false
    bind_addresses: ['0.0.0.0']
database:
  name: psycopg2
  args:
    host: db.internal.example.com
    database: synapse
"""
    r1 = audit_config(parse_yaml_safe(insecure))
    rules1 = {f["rule"] for f in r1["findings"]}
    assert "SYN-001" in rules1 and "SYN-003" in rules1 and "SYN-004" in rules1 and "SYN-005" in rules1 and "SYN-006" in rules1 and "SYN-008" in rules1, rules1
    assert r1["score"] <= 15

    secure = """
server_name: matrix.example.com
public_baseurl: https://matrix.example.com/
enable_registration: false
allow_guest_access: false
registration_shared_secret: "K9x!mP2vQ8#zL4wR7@nT5yB1cF6jH3dS"
macaroon_secret_key: "Z8q@wE3rT6#yU9iO2$pA5sD7fG1hJ4kL"
form_secret: "M2n$bV5cX8#zL1kJ4@hG7fD9sA3pO6iU"
url_preview_enabled: true
url_preview_ip_range_blacklist:
  - '127.0.0.0/8'
  - '10.0.0.0/8'
  - '169.254.0.0/16'
  - '192.168.0.0/16'
listeners:
  - port: 8008
    tls: false
    bind_addresses: ['127.0.0.1']
database:
  name: psycopg2
  args:
    host: db.internal.example.com
    sslmode: require
"""
    r2 = audit_config(parse_yaml_safe(secure))
    assert r2["total_findings"] == 0 and r2["score"] == 100, r2
    print(f"SYNAPSE_AUDIT_SELFTEST_PASS: insecure_findings={r1['total_findings']} (score={r1['score']}), secure_findings={r2['total_findings']} (score={r2['score']})")

def main():
    ap = argparse.ArgumentParser(description="Matrix Synapse homeserver.yaml security auditor")
    ap.add_argument("file", nargs="?", help="Path to homeserver.yaml")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.file:
        ap.error("Provide a homeserver.yaml path or --self-test")
    try:
        with open(args.file, "r", encoding="utf-8") as fh:
            res = audit_config(parse_yaml_safe(fh.read()))
    except Exception as exc:
        print(f"Error reading/parsing {args.file}: {exc}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Score: {res['score']}/100 ({res['total_findings']} findings)")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule']}: {f['message']}")
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]):
        sys.exit(1)

if __name__ == "__main__":
    main()
