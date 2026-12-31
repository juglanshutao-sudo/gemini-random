#!/usr/bin/env python3
"""Self-hosted Zulip settings.py / zulip.conf Security Auditor (Batch 72 P06).
Static AST + INI security scanner (never executes untrusted Python code).
"""
from __future__ import annotations
import argparse
import ast
import configparser
import json
import sys
from pathlib import Path

WEAK_SECRETS = {"", "changeme", "secret", "development", "zulip-secret-key", "replace-me"}


def _eval_node(node: ast.AST):
    try:
        return ast.literal_eval(node)
    except (ValueError, SyntaxError):
        return ast.unparse(node) if hasattr(ast, "unparse") else "<expr>"


def parse_zulip_settings_py(text: str) -> dict:
    tree = ast.parse(text.lstrip("\ufeff"))
    cfg: dict = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            val = _eval_node(node.value)
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    cfg[tgt.id] = val
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            cfg[node.target.id] = _eval_node(node.value)
        elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
            key = node.target.id
            add_val = _eval_node(node.value)
            prev = cfg.get(key)
            if isinstance(prev, (list, tuple)) and isinstance(add_val, (list, tuple)):
                cfg[key] = list(prev) + list(add_val)
            else:
                cfg[key] = f"{prev or ''} + {add_val}"
    return cfg


def parse_zulip_conf(text: str) -> dict:
    cp = configparser.ConfigParser(interpolation=None)
    cp.read_string(text.lstrip("\ufeff"))
    out: dict = {}
    for sec in cp.sections():
        for k, v in cp.items(sec):
            out[f"{sec}.{k}"] = v.strip()
    return out


def audit_zulip_config(cfg: dict) -> dict:
    findings: list[dict] = []

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "key": key,
            "message": message,
            "remediation": remediation,
        })

    # 1. DEBUG mode
    if cfg.get("DEBUG") is True or str(cfg.get("DEBUG", "")).lower() == "true":
        add("ZUL-001", "CRITICAL", "DEBUG", "生产环境开启 DEBUG=True，异常堆栈可能泄露密钥与内部路径。", "在 /etc/zulip/settings.py 中移除或设置 DEBUG = False。")

    # 2. ALLOWED_HOSTS wildcard
    allowed = cfg.get("ALLOWED_HOSTS")
    if isinstance(allowed, (list, tuple)) and ("*" in allowed or any(str(x).strip() == "*" for x in allowed)):
        add("ZUL-002", "HIGH", "ALLOWED_HOSTS", "ALLOWED_HOSTS 包含通配符 '*'，存在 HTTP Host Header 注入风险。", "仅允许受信任的 EXTERNAL_HOST 域名。")

    # 3. DevAuthBackend enabled (works for list/tuple and ast.unparse string expressions)
    backends = cfg.get("AUTHENTICATION_BACKENDS", [])
    if isinstance(backends, (list, tuple)):
        has_dev_auth = any("DevAuthBackend" in str(b) for b in backends)
    else:
        has_dev_auth = "DevAuthBackend" in str(backends)
    if has_dev_auth:
        add("ZUL-003", "CRITICAL", "AUTHENTICATION_BACKENDS", "启用了仅限开发环境的 DevAuthBackend，可无密码登录任意账户。", "生产环境严禁启用 DevAuthBackend。")

    # 4. SECRET_KEY weakness (if defined in settings)
    if "SECRET_KEY" in cfg:
        sk = str(cfg["SECRET_KEY"])
        if sk.lower() in WEAK_SECRETS or len(sk) < 32:
            add("ZUL-004", "CRITICAL", "SECRET_KEY", "SECRET_KEY 过短或为弱占位值。", "通过 zulip-secrets.conf 使用 >=32 字节高熵随机密钥。")

    # 5. EXTERNAL_HOST check
    ext_host = str(cfg.get("EXTERNAL_HOST", "")).strip()
    if ext_host:
        if ext_host.lower().startswith("http://"):
            add("ZUL-005", "HIGH", "EXTERNAL_HOST", "EXTERNAL_HOST 显式使用明文 http://。", "使用纯域名并配合 Nginx HTTPS 终止。")
        elif ext_host.lower() in ("localhost", "127.0.0.1", "::1", "zulip.example.com"):
            add("ZUL-005", "MEDIUM", "EXTERNAL_HOST", f"EXTERNAL_HOST 仍为示例或本地主机 ({ext_host})。", "配置实际生产域名。")

    # 6. SMTP TLS/SSL (Django defaults both EMAIL_USE_TLS and EMAIL_USE_SSL to False when omitted)
    if cfg.get("EMAIL_HOST") and cfg.get("EMAIL_USE_TLS") is not True and cfg.get("EMAIL_USE_SSL") is not True:
        add("ZUL-006", "HIGH", "EMAIL_USE_TLS", "已配置外部 SMTP 但未启用 EMAIL_USE_TLS 或 EMAIL_USE_SSL（Django 默认均为 False）。", "设置 EMAIL_USE_TLS = True 或 EMAIL_USE_SSL = True。")

    # 7. Remote PostgreSQL SSL
    remote_db = str(cfg.get("REMOTE_POSTGRES_HOST", cfg.get("postgresql.host", ""))).strip()
    sslmode = str(cfg.get("REMOTE_POSTGRES_SSLMODE", cfg.get("postgresql.sslmode", ""))).strip().lower()
    if remote_db and remote_db.lower().strip("[]") not in ("localhost", "127.0.0.1", "::1") and sslmode not in ("require", "verify-ca", "verify-full"):
        add("ZUL-007", "HIGH", "REMOTE_POSTGRES_SSLMODE", f"远程 PostgreSQL ({remote_db}) 未强制 SSL（当前 sslmode={sslmode or '未设置'}）。", "配置 REMOTE_POSTGRES_SSLMODE = 'verify-full' 或 'require'。")

    # 8. Open realm creation & rate limiting
    if cfg.get("OPEN_REALM_CREATION") is True:
        add("ZUL-008", "MEDIUM", "OPEN_REALM_CREATION", "OPEN_REALM_CREATION=True 允许任意访客在实例上创建新组织。", "私有自托管部署应设为 False。")
    if cfg.get("RATE_LIMITING") is False:
        add("ZUL-009", "HIGH", "RATE_LIMITING", "RATE_LIMITING=False 关闭了 API/登录限流，易遭暴力破解与 DoS。", "保持 RATE_LIMITING = True。")
    if cfg.get("TWO_FACTOR_AUTHENTICATION_ENABLED") is False:
        add("ZUL-010", "MEDIUM", "TWO_FACTOR_AUTHENTICATION_ENABLED", "关闭了双因素认证支持，管理员与成员账户缺少 MFA 防护。", "启用 TWO_FACTOR_AUTHENTICATION_ENABLED = True。")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights.get(f["severity"], 0) for f in findings))
    return {
        "score": score,
        "finding_count": len(findings),
        "severity_counts": {s: sum(1 for f in findings if f["severity"] == s) for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW")},
        "findings": findings,
    }


def self_test() -> None:
    vuln_py = """
DEBUG: bool = True
ALLOWED_HOSTS = ["*"]
EXTERNAL_HOST = "HTTP://chat.example.com"
SECRET_KEY = "changeme"
AUTHENTICATION_BACKENDS = ("zproject.backends.EmailAuthBackend",)
AUTHENTICATION_BACKENDS += ("zproject.backends.DevAuthBackend",)
EMAIL_HOST = "smtp.example.com"
REMOTE_POSTGRES_HOST = "10.1.2.3"
OPEN_REALM_CREATION = True
RATE_LIMITING = False
TWO_FACTOR_AUTHENTICATION_ENABLED = False
"""
    rv = audit_zulip_config(parse_zulip_settings_py(vuln_py))
    assert rv["severity_counts"]["CRITICAL"] == 3 and rv["finding_count"] == 10, rv

    hard_py = """
DEBUG = False
ALLOWED_HOSTS = ["chat.company.org"]
EXTERNAL_HOST = "chat.company.org"
AUTHENTICATION_BACKENDS = ("zproject.backends.EmailAuthBackend", "zproject.backends.SAMLAuthBackend")
EMAIL_HOST = "smtp.company.org"
EMAIL_USE_TLS = True
REMOTE_POSTGRES_HOST = "db.company.org"
REMOTE_POSTGRES_SSLMODE = "verify-full"
OPEN_REALM_CREATION = False
RATE_LIMITING = True
TWO_FACTOR_AUTHENTICATION_ENABLED = True
"""
    rh = audit_zulip_config(parse_zulip_settings_py(hard_py))
    assert rh["finding_count"] == 0 and rh["score"] == 100, rh

    conf_txt = "[postgresql]\nhost = 10.2.0.5\nsslmode = disable\n"
    rc = audit_zulip_config(parse_zulip_conf(conf_txt))
    assert rc["finding_count"] == 1 and rc["findings"][0]["rule_id"] == "ZUL-007", rc
    print(f"ZULIP AUDIT SELF-TEST PASS: vuln_findings={rv['finding_count']}, hardened_score={rh['score']}, ini_findings={rc['finding_count']}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Zulip settings.py / zulip.conf Security Auditor")
    ap.add_argument("config_file", nargs="?", help="Path to settings.py or zulip.conf")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config_file:
        ap.error("Provide config_file or --self-test")
    p = Path(args.config_file)
    try:
        txt = p.read_text(encoding="utf-8")
        cfg = parse_zulip_conf(txt) if p.suffix.lower() in (".conf", ".ini") else parse_zulip_settings_py(txt)
    except (OSError, SyntaxError, configparser.Error) as exc:
        print(f"ERROR: failed to parse {p}: {exc}", file=sys.stderr)
        sys.exit(2)
    res = audit_zulip_config(cfg)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Security Score: {res['score']}/100 | Findings: {res['finding_count']}")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']} -> {f['remediation']}")
    sys.exit(1 if res["severity_counts"]["CRITICAL"] > 0 else 0)


if __name__ == "__main__":
    main()
