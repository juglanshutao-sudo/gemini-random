#!/usr/bin/env python3
"""Apache Guacamole guacamole.properties Security Auditor (P05, gem90m5)."""
import argparse
import json
import re
import sys

WEAK_SECRETS = {"guacamole", "password", "admin", "changeme", "root", "123456", "guac", "secret", "test"}


def parse_properties(text):
    props = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("!"):
            continue
        m = re.match(r"^([^:=\s]+)\s*[:=]\s*(.*)$", s)
        if m:
            props[m.group(1).strip().lower()] = m.group(2).strip()
    return props


def audit_guacamole(text):
    p = parse_properties(text)
    findings = []

    def add(rule_id, sev, msg, rec):
        findings.append({"id": rule_id, "severity": sev, "message": msg, "remediation": rec})

    if p.get("guacd-ssl", "false").lower() != "true":
        add("GUAC-01", "HIGH", "guacd-ssl 未启用，Guacamole Web 与 guacd 之间远程桌面流量明文传输。",
            "设置 guacd-ssl: true 并配置 guacd 证书。")

    db_pass_keys = [k for k in ("mysql-password", "postgresql-password", "sqlserver-password") if p.get(k)]
    for k in db_pass_keys:
        val = p[k]
        if val.lower() in WEAK_SECRETS or len(val) < 12:
            add("GUAC-02", "CRITICAL", f"数据库认证密码 {k} 过弱或为默认占位符。",
                "更换为至少 16 位高熵随机密码并通过 Secrets 注入。")

    if "mysql-hostname" in p and p.get("mysql-ssl-mode", "disabled").lower() in ("disabled", "preferred", ""):
        add("GUAC-03", "HIGH", f"MySQL SSL 模式过弱（当前：{p.get('mysql-ssl-mode', '未配置')}）。",
            "设置 mysql-ssl-mode: verify-full 或 required。")

    if "postgresql-hostname" in p and p.get("postgresql-ssl-mode", "disable").lower() in ("disable", "allow", "prefer", ""):
        add("GUAC-04", "HIGH", f"PostgreSQL SSL 模式过弱（当前：{p.get('postgresql-ssl-mode', '未配置')}）。",
            "设置 postgresql-ssl-mode: verify-full 或 require。")

    if "ldap-hostname" in p and p.get("ldap-encryption-method", "none").lower() not in ("ssl", "starttls"):
        add("GUAC-05", "CRITICAL", "LDAP 认证未启用 SSL/StartTLS，凭据可能明文泄露。",
            "设置 ldap-encryption-method: ssl 或 starttls。")

    if "totp-issuer" not in p and "duo-api-hostname" not in p:
        add("GUAC-06", "MEDIUM", "未检测到 TOTP 或 Duo 多因素认证配置。",
            "启用 guacamole-auth-totp 并配置 totp-issuer。")

    if p.get("mysql-auto-create-accounts", "false").lower() == "true" or p.get("postgresql-auto-create-accounts", "false").lower() == "true":
        add("GUAC-07", "MEDIUM", "已开启数据库自动建号（auto-create-accounts），可能扩大 SSO/LDAP 越权面。",
            "若非受控企业 IdP，建议关闭 auto-create-accounts。")

    timeout = p.get("api-session-timeout")
    if timeout is not None:
        try:
            if int(timeout) > 60 or int(timeout) <= 0:
                add("GUAC-08", "LOW", f"api-session-timeout={timeout} 分钟超出推荐范围（15–60 分钟）。",
                    "将 api-session-timeout 限制在 30–60 分钟内。")
        except ValueError:
            add("GUAC-08", "LOW", f"api-session-timeout 非法数值：{timeout}。", "配置合法正整数分钟数。")

    if p.get("enable-environment-properties", "false").lower() != "true" and db_pass_keys:
        add("GUAC-09", "LOW", "密钥明文写入 guacamole.properties 且未开启环境变量覆盖。",
            "启用 enable-environment-properties: true 并改用环境变量管理机密。")

    sev_weight = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(sev_weight[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def self_test():
    vuln = """
    guacd-hostname: 127.0.0.1
    guacd-port: 4822
    guacd-ssl: false
    mysql-hostname: db.internal
    mysql-password: guacamole
    mysql-ssl-mode: disabled
    ldap-hostname: ldap.internal
    ldap-encryption-method: none
    mysql-auto-create-accounts: true
    api-session-timeout: 720
    """
    r_vuln = audit_guacamole(vuln)
    ids = {f["id"] for f in r_vuln["findings"]}
    for req in ("GUAC-01", "GUAC-02", "GUAC-03", "GUAC-05", "GUAC-06", "GUAC-07", "GUAC-08"):
        assert req in ids, f"Missing expected finding {req}"
    assert r_vuln["score"] <= 20

    safe = """
    guacd-hostname: 127.0.0.1
    guacd-ssl: true
    postgresql-hostname: db.internal
    postgresql-password: X9#mK2!qL8@vR4$pT7^wN1
    postgresql-ssl-mode: verify-full
    ldap-hostname: ldap.internal
    ldap-encryption-method: ssl
    totp-issuer: CorpBastion
    api-session-timeout: 30
    enable-environment-properties: true
    """
    r_safe = audit_guacamole(safe)
    assert r_safe["total_findings"] == 0 and r_safe["score"] == 100, f"Unexpected findings: {r_safe}"
    print(f"GUACAMOLE AUDITOR SELF-TEST PASS: vuln_score={r_vuln['score']} ({len(ids)} findings), safe_score={r_safe['score']}")


def main():
    ap = argparse.ArgumentParser(description="Apache Guacamole guacamole.properties security auditor")
    ap.add_argument("file", nargs="?", help="Path to guacamole.properties")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in tests")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide guacamole.properties path or --self-test")
    with open(args.file, encoding="utf-8") as fh:
        res = audit_guacamole(fh.read())
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Score: {res['score']}/100 | Findings: {res['total_findings']}")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['id']}: {f['message']} -> {f['remediation']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)


if __name__ == "__main__":
    main()
