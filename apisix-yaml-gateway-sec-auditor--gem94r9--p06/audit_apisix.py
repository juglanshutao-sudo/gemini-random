#!/usr/bin/env python3
"""Apache APISIX (config.yaml) API Gateway Security Configuration Auditor."""
import argparse
import ipaddress
import json
from pathlib import Path
import yaml

SEVERITY_WEIGHT = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
DEFAULT_ADMIN_KEYS = {
    "edd1c9f034335f136f87ad84b625c8f1",  # APISIX default admin key (CVE-2020-13945 context)
    "4054f7cf07e344346cd3f287985e76a2",  # APISIX default viewer key
}
WEAK_TLS_TOKENS = {"TLSv1", "TLSv1.0", "TLSv1.1", "SSLv2", "SSLv3"}

def audit_apisix_config(cfg: dict) -> dict:
    findings = []
    apisix = cfg.get("apisix", {}) or {}
    deployment = cfg.get("deployment", {}) or {}
    admin = deployment.get("admin", {}) or {}
    etcd = deployment.get("etcd", {}) or {}
    nginx = cfg.get("nginx_config", {}) or {}
    ssl = apisix.get("ssl", {}) or {}
    control = apisix.get("control", {}) or {}

    def add(rule_id, severity, cwe, title, detail, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "cwe": cwe,
            "title": title, "detail": detail, "remediation": remediation
        })

    # APX-001: Missing, default, or weak Admin API keys
    admin_keys = admin.get("admin_key") or []
    if not admin_keys:
        add("APX-001", "CRITICAL", "CWE-798", "Missing or default APISIX Admin API key",
            "deployment.admin.admin_key is unset/empty; APISIX falls back to well-known default admin keys.",
            "Explicitly configure deployment.admin.admin_key with 32+ byte random secrets via env/vault.")
    else:
        for item in admin_keys:
            key = str(item.get("key", "")) if isinstance(item, dict) else ""
            if key in DEFAULT_ADMIN_KEYS or len(key) < 24:
                add("APX-001", "CRITICAL", "CWE-798", "Default or weak APISIX Admin API key",
                    f"Admin key for role '{item.get('role', '?') if isinstance(item, dict) else '?'}' uses a known default or <24-char secret.",
                    "Rotate all deployment.admin.admin_key values to 32+ byte random secrets via env/vault.")
                break

    # APX-002: Admin API authentication disabled
    if admin.get("admin_key_required") is False:
        add("APX-002", "CRITICAL", "CWE-306", "Admin API key authentication disabled",
            "deployment.admin.admin_key_required=false allows unauthenticated route/Lua injection.",
            "Set deployment.admin.admin_key_required: true.")

    # APX-003: allow_admin wildcard or overly broad CIDR (prefixlen <= 8)
    allow_admin = admin.get("allow_admin") or []
    def _is_broad_cidr(cidr_str):
        s = str(cidr_str).strip()
        if s in ("0.0.0.0/0", "::/0"):
            return True
        try:
            return ipaddress.ip_network(s, strict=False).prefixlen <= 8
        except ValueError:
            return False
    if not allow_admin or any(_is_broad_cidr(c) for c in allow_admin):
        add("APX-003", "CRITICAL", "CWE-284", "Admin API allow_admin permits all networks",
            f"deployment.admin.allow_admin={allow_admin} exposes Admin API globally.",
            "Restrict deployment.admin.allow_admin to 127.0.0.0/24 or internal admin bastion CIDRs.")

    # APX-004: admin_listen bound to 0.0.0.0 without mTLS
    admin_listen = admin.get("admin_listen", {}) or {}
    if admin_listen.get("ip") in ("0.0.0.0", "::", "*"):
        add("APX-004", "HIGH", "CWE-668", "Admin API listener bound to wildcard interface",
            f"deployment.admin.admin_listen.ip={admin_listen.get('ip')}.",
            "Bind admin_listen.ip to 127.0.0.1 or a private management interface and enable https_admin.")

    # APX-005: HTTPS for Admin API disabled
    if admin.get("https_admin") is not True:
        add("APX-005", "HIGH", "CWE-319", "Admin API HTTPS disabled",
            "deployment.admin.https_admin is not true; X-API-KEY travels in cleartext.",
            "Set deployment.admin.https_admin: true with valid admin_api_mtls certificates.")

    # APX-006: Admin CORS enabled
    if admin.get("enable_admin_cors") is True:
        add("APX-006", "MEDIUM", "CWE-942", "Admin API CORS enabled",
            "deployment.admin.enable_admin_cors=true widens browser-based CSRF/SSRF attack surface.",
            "Set deployment.admin.enable_admin_cors: false unless strictly required behind an auth proxy.")

    # APX-007: Dev mode enabled
    if apisix.get("enable_dev_mode") is True:
        add("APX-007", "HIGH", "CWE-489", "APISIX enable_dev_mode enabled",
            "apisix.enable_dev_mode=true reduces worker isolation and exposes debug behavior.",
            "Set apisix.enable_dev_mode: false in production.")

    # APX-008: Weak TLS protocols
    protos = str(ssl.get("ssl_protocols", ""))
    if set(protos.split()) & WEAK_TLS_TOKENS:
        add("APX-008", "HIGH", "CWE-327", "Deprecated TLS/SSL protocols enabled",
            f"apisix.ssl.ssl_protocols='{protos}' permits legacy TLS 1.0/1.1 or SSL.",
            "Set apisix.ssl.ssl_protocols: 'TLSv1.2 TLSv1.3'.")

    # APX-009: etcd TLS / verification disabled
    etcd_tls = etcd.get("tls", {}) or {}
    etcd_hosts = etcd.get("host") or []
    if any(str(h).strip().lower().startswith("http://") for h in etcd_hosts) or etcd_tls.get("verify") is False:
        add("APX-009", "HIGH", "CWE-295", "etcd connection uses plaintext HTTP or disables TLS verify",
            f"deployment.etcd.host={etcd_hosts}, tls.verify={etcd_tls.get('verify')}.",
            "Use https:// etcd endpoints with deployment.etcd.tls.verify: true and client certificates.")

    # APX-010: Control API exposed externally
    if apisix.get("enable_control") is True and control.get("ip") in ("0.0.0.0", "::", "*"):
        add("APX-010", "HIGH", "CWE-668", "Control API exposed on wildcard address",
            f"apisix.control.ip={control.get('ip')} exposes unauthenticated control endpoints.",
            "Bind apisix.control.ip to 127.0.0.1.")

    # APX-011: Server version header disclosure
    if apisix.get("enable_server_tokens") is True:
        add("APX-011", "LOW", "CWE-200", "Server header tokens enabled",
            "apisix.enable_server_tokens=true leaks APISIX version in HTTP responses.",
            "Set apisix.enable_server_tokens: false.")

    deduction = sum(SEVERITY_WEIGHT.get(f["severity"], 0) for f in findings)
    score = max(0, 100 - deduction)
    return {
        "tool": "apisix-yaml-gateway-sec-auditor",
        "score": score,
        "risk_level": "CRITICAL" if score < 40 else ("HIGH" if score < 70 else ("MEDIUM" if score < 90 else "LOW")),
        "finding_count": len(findings),
        "findings": findings,
    }

VULN_CFG = """
apisix:
  enable_dev_mode: true
  enable_server_tokens: true
  enable_control: true
  control:
    ip: 0.0.0.0
    port: 9090
  ssl:
    ssl_protocols: "TLSv1.0 TLSv1.1 TLSv1.2"
deployment:
  admin:
    admin_key_required: false
    enable_admin_cors: true
    https_admin: false
    admin_listen:
      ip: 0.0.0.0
      port: 9180
    allow_admin:
      - 0.0.0.0/0
    admin_key:
      - name: admin
        key: edd1c9f034335f136f87ad84b625c8f1
        role: admin
  etcd:
    host:
      - "http://127.0.0.1:2379"
    tls:
      verify: false
"""

HARD_CFG = """
apisix:
  enable_dev_mode: false
  enable_server_tokens: false
  enable_control: true
  control:
    ip: 127.0.0.1
    port: 9090
  ssl:
    ssl_protocols: "TLSv1.2 TLSv1.3"
deployment:
  admin:
    admin_key_required: true
    enable_admin_cors: false
    https_admin: true
    admin_listen:
      ip: 127.0.0.1
      port: 9180
    allow_admin:
      - 127.0.0.0/24
    admin_key:
      - name: admin
        key: "9f8e7d6c5b4a39281726354453627180abcdef12"
        role: admin
  etcd:
    host:
      - "https://10.0.0.10:2379"
    tls:
      verify: true
"""

def self_test():
    v = audit_apisix_config(yaml.safe_load(VULN_CFG))
    h = audit_apisix_config(yaml.safe_load(HARD_CFG))
    assert v["finding_count"] == 11 and v["score"] == 0, f"Unexpected vuln: {v}"
    assert h["finding_count"] == 0 and h["score"] == 100, f"Unexpected hardened: {h}"
    print(f"APISIX AUDITOR SELF-TEST PASS (vuln={v['finding_count']} findings/score={v['score']}, hardened={h['finding_count']} findings/score={h['score']})")

def main():
    ap = argparse.ArgumentParser(description="Audit Apache APISIX config.yaml for security risks")
    ap.add_argument("config", nargs="?", help="Path to config.yaml")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        ap.error("Provide a config.yaml path or --self-test")
    res = audit_apisix_config(yaml.safe_load(Path(args.config).read_text(encoding="utf-8")) or {})
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Score: {res['score']}/100 ({res['risk_level']}) — {res['finding_count']} findings")
        for f in res["findings"]:
            print(f"  [{f['severity']}] {f['rule_id']} ({f['cwe']}): {f['title']} -> {f['remediation']}")

if __name__ == "__main__":
    main()
