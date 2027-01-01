#!/usr/bin/env python3
"""Cloudflare Tunnel (cloudflared config.yml) Security Auditor (Batch 104 P10)."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse
import yaml

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}


def audit_cloudflared(text: str) -> dict:
    findings = []

    def add(rid, sev, path, msg, fix):
        findings.append({"rule_id": rid, "severity": sev, "path": path, "message": msg, "remediation": fix})

    try:
        cfg = yaml.safe_load(text) or {}
    except Exception as e:
        add("CFD-000", "HIGH", "root", f"YAML 语法解析失败: {e}", "修复 config.yml 缩进与语法。")
        return {"tool": "cloudflared-yaml-tunnel-sec-auditor", "score": 0, "findings_count": 1, "findings": findings}

    if not isinstance(cfg, dict):
        add("CFD-000", "HIGH", "root", "YAML 根节点必须为映射对象。", "检查 config.yml 结构。")
        return {"tool": "cloudflared-yaml-tunnel-sec-auditor", "score": 0, "findings_count": 1, "findings": findings}

    # CFD-001: Global originRequest.noTLSVerify
    global_or = cfg.get("originRequest") if isinstance(cfg.get("originRequest"), dict) else {}
    if global_or.get("noTLSVerify") is True:
        add("CFD-001", "CRITICAL", "originRequest.noTLSVerify", "全局启用 noTLSVerify: true，禁用源站 TLS 证书校验，内网流量可遭中间人劫持。", "移除 noTLSVerify 并通过 originRequest.caPool 指定受信任 CA 证书。")

    # CFD-002: metrics bound to 0.0.0.0
    metrics = str(cfg.get("metrics", ""))
    if metrics.startswith(("0.0.0.0:", "[::]:", ":")):
        add("CFD-002", "HIGH", "metrics", f"metrics={metrics} 暴露 Prometheus 指标与 pprof 调试接口到全网卡。", "绑定至 127.0.0.1:2000。")

    # CFD-003: loglevel debug
    if str(cfg.get("loglevel", "")).lower() == "debug":
        add("CFD-003", "LOW", "loglevel", "loglevel=debug 可能记录敏感隧道元数据。", "生产环境设为 info 或 warn。")

    # CFD-004: credentials-file path check
    cred_file = str(cfg.get("credentials-file", ""))
    if cred_file and (cred_file.startswith("/tmp/") or cred_file.startswith("./")):
        add("CFD-004", "MEDIUM", "credentials-file", f"隧道凭证路径 '{cred_file}' 位于临时或相对目录，存在权限泄漏风险。", "存放在 /etc/cloudflared/ 并设置 chmod 600。")

    # CFD-005..009: ingress rules
    ingress = cfg.get("ingress")
    if not isinstance(ingress, list) or not ingress:
        add("CFD-005", "HIGH", "ingress", "缺少 ingress 路由表。", "显式声明允许暴露的 hostname 及末尾 catch-all 规则。")
    else:
        last = ingress[-1] if isinstance(ingress[-1], dict) else {}
        if "hostname" in last or "path" in last or str(last.get("service", "")).strip().lower() not in ("http_status:404", "http_status:403", "http_status:503"):
            add("CFD-005", "HIGH", "ingress[-1]", "末尾缺少默认拒绝兜底规则 (service: http_status:404)，未匹配流量可能落入内部默认源站。", "在 ingress 末尾添加 - service: http_status:404。")

        for idx, rule in enumerate(ingress):
            if not isinstance(rule, dict):
                continue
            hn = str(rule.get("hostname", ""))
            svc = str(rule.get("service", ""))
            ror = rule.get("originRequest") if isinstance(rule.get("originRequest"), dict) else {}
            rpath = f"ingress[{idx}]"

            if ror.get("noTLSVerify") is True:
                add("CFD-006", "CRITICAL", f"{rpath}.originRequest.noTLSVerify", f"路由 {hn or svc} 禁用源站 TLS 校验 (noTLSVerify: true)。", "使用合法证书或配置 caPool。")

            if hn == "*" or hn.startswith("*."):
                add("CFD-007", "MEDIUM", f"{rpath}.hostname", f"通配符主机名 '{hn}' 扩大公网暴露面。", "拆分为显式子域名列表并配合 Cloudflare Access。")

            svc_l = svc.strip().lower()
            if svc_l.startswith(("ssh://", "rdp://", "smb://", "tcp://")):
                acc = ror.get("access") if isinstance(ror.get("access"), dict) else {}
                has_team = bool(str(acc.get("teamName", "")).strip())
                aud_tag = acc.get("audTag")
                has_aud = bool(aud_tag) if isinstance(aud_tag, list) else bool(str(aud_tag or "").strip())
                if acc.get("required") is not True or not has_team or not has_aud:
                    add("CFD-008", "CRITICAL", f"{rpath}.service", f"非 HTTP 基础设施协议 ({svc}) 未完整配置 Zero Trust JWT 校验 (required/teamName/audTag)。", "设置 originRequest.access.required: true 并配置有效的 teamName 与 audTag。")

            if svc_l.startswith("http://"):
                try:
                    u = urlparse(svc)
                    if u.hostname and u.hostname not in LOOPBACK_HOSTS:
                        add("CFD-009", "HIGH", f"{rpath}.service", f"跨主机明文 HTTP 源站 ({svc}) 在局域网段无 TLS 加密。", "升级源站为 https:// 并配置 caPool，或仅代理本机回环服务。")
                except ValueError:
                    pass

    # CFD-010: autoupdate / warp-routing check
    warp = cfg.get("warp-routing") if isinstance(cfg.get("warp-routing"), dict) else {}
    if warp.get("enabled") is True and not isinstance(ingress, list):
        add("CFD-010", "MEDIUM", "warp-routing", "启用了 warp-routing 但未配合显式策略审计。", "确保 Zero Trust Gateway 策略限制私网 CIDR 访问。")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"tool": "cloudflared-yaml-tunnel-sec-auditor", "score": score, "findings_count": len(findings), "findings": findings}


def self_test():
    bad = """
    tunnel: 6ff42ae2-765d-4adf-8112-31c55c1551ef
    credentials-file: /tmp/tunnel.json
    metrics: 0.0.0.0:2000
    loglevel: debug
    originRequest:
      noTLSVerify: true
    ingress:
      - hostname: "*.corp.example"
        service: http://10.0.0.50:8080
        originRequest:
          noTLSVerify: true
      - hostname: ssh.corp.example
        service: ssh://10.0.0.10:22
      - service: http://10.0.0.99:80
    """
    r1 = audit_cloudflared(bad)
    ids = {f["rule_id"] for f in r1["findings"]}
    for must in ("CFD-001", "CFD-002", "CFD-003", "CFD-004", "CFD-005", "CFD-006", "CFD-007", "CFD-008", "CFD-009"):
        assert must in ids, f"Missing {must}"

    good = """
    tunnel: 6ff42ae2-765d-4adf-8112-31c55c1551ef
    credentials-file: /etc/cloudflared/6ff42ae2.json
    metrics: 127.0.0.1:2000
    loglevel: info
    ingress:
      - hostname: app.corp.example
        service: https://10.0.0.50:8443
        originRequest:
          caPool: /etc/cloudflared/corp-ca.pem
      - hostname: ssh.corp.example
        service: ssh://127.0.0.1:22
        originRequest:
          access:
            required: true
            teamName: corp
            audTag: ["aud-12345"]
      - service: http_status:404
    """
    r2 = audit_cloudflared(good)
    assert r2["findings_count"] == 0 and r2["score"] == 100, f"Unexpected: {r2}"
    print(f"CLOUDFLARED SELF-TEST PASS: insecure_findings={r1['findings_count']}, secure_score={r2['score']}")


def main():
    ap = argparse.ArgumentParser(description="Cloudflare Tunnel config.yml Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide a config.yml path or --self-test")
    res = audit_cloudflared(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else f"Score: {res['score']}/100 ({res['findings_count']} findings)")


if __name__ == "__main__":
    main()
