#!/usr/bin/env python3
"""Redpanda (redpanda.yaml) Broker Security Configuration Auditor."""
import argparse
import json
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

SEVERITY_WEIGHT = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}

def _parse_yaml_fallback(text: str) -> dict:
    if yaml is not None:
        return yaml.safe_load(text) or {}
    raise RuntimeError("PyYAML is required to parse redpanda.yaml")

def _get(d: dict, *keys, default=None):
    cur = d
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur

def audit_redpanda_config(cfg: dict) -> dict:
    findings = []
    rp = cfg.get("redpanda", {}) if isinstance(cfg, dict) else {}
    sr = cfg.get("schema_registry", {}) if isinstance(cfg, dict) else {}
    pp = cfg.get("pandaproxy", {}) if isinstance(cfg, dict) else {}

    def add(rule_id, severity, cwe, title, detail, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "cwe": cwe,
            "title": title, "detail": detail, "remediation": remediation
        })

    # RP-001: Developer mode enabled
    if rp.get("developer_mode") is True:
        add("RP-001", "HIGH", "CWE-489", "developer_mode enabled in production",
            "redpanda.developer_mode=true bypasses hardware/fsync safety checks.",
            "Set redpanda.developer_mode: false for production clusters.")

    # RP-002: Kafka API TLS disabled
    kafka_tls = rp.get("kafka_api_tls") or []
    if not kafka_tls or not any(isinstance(x, dict) and x.get("enabled") is True for x in kafka_tls):
        add("RP-002", "CRITICAL", "CWE-319", "Kafka API TLS not enabled",
            "redpanda.kafka_api_tls has no enabled TLS listener; client traffic is plaintext.",
            "Configure redpanda.kafka_api_tls with enabled: true, cert_file, key_file, and truststore_file.")
    else:
        for idx, item in enumerate(kafka_tls):
            if isinstance(item, dict) and item.get("enabled") and not item.get("require_client_auth"):
                add("RP-003", "MEDIUM", "CWE-295", f"Kafka API TLS listener #{idx} lacks mTLS client auth",
                    "require_client_auth is false/omitted on Kafka TLS listener.",
                    "Set require_client_auth: true or enforce SASL SCRAM-SHA-256/512.")

    # RP-004: SASL authentication disabled
    if rp.get("enable_sasl") is not True:
        add("RP-004", "CRITICAL", "CWE-306", "Kafka SASL authentication disabled",
            "redpanda.enable_sasl is not true; unauthenticated clients may access topics.",
            "Set redpanda.enable_sasl: true and configure superusers.")

    # RP-005: Missing superusers when SASL enabled
    if rp.get("enable_sasl") is True and not (rp.get("superusers") or []):
        add("RP-005", "MEDIUM", "CWE-287", "No superusers defined with SASL enabled",
            "redpanda.superusers is empty; administrative RBAC bootstrap cannot be enforced.",
            "Define explicit least-privilege admin principals in redpanda.superusers.")

    # RP-006: Admin API bound to wildcard without TLS
    admin_eps = rp.get("admin") or []
    admin_tls = rp.get("admin_api_tls") or []
    admin_tls_on = any(isinstance(x, dict) and x.get("enabled") is True for x in admin_tls)
    if not admin_tls_on:
        add("RP-006", "HIGH", "CWE-319", "Admin API TLS disabled",
            "redpanda.admin_api_tls is not enabled; cluster management API runs over HTTP.",
            "Enable redpanda.admin_api_tls with require_client_auth: true.")
    for ep in admin_eps:
        addr = ep.get("address", "") if isinstance(ep, dict) else ""
        if addr in ("0.0.0.0", "::", "*"):
            add("RP-007", "HIGH", "CWE-668", "Admin API exposed on wildcard interface",
                f"redpanda.admin listens on {addr}; cluster control plane is network-exposed.",
                "Bind redpanda.admin to 127.0.0.1 or a private management VLAN with mTLS.")
            break

    # RP-008: Internal RPC TLS disabled
    rpc_tls = rp.get("rpc_server_tls") or {}
    if not (isinstance(rpc_tls, dict) and rpc_tls.get("enabled") is True):
        add("RP-008", "HIGH", "CWE-319", "Inter-broker RPC TLS disabled",
            "redpanda.rpc_server_tls.enabled is not true; Raft replication traffic is unencrypted.",
            "Enable redpanda.rpc_server_tls with require_client_auth: true.")

    # RP-009: Auto topic creation enabled
    if rp.get("auto_create_topics_enabled") is True:
        add("RP-009", "MEDIUM", "CWE-284", "auto_create_topics_enabled is true",
            "Arbitrary clients can implicitly create topics and exhaust broker metadata/partitions.",
            "Set redpanda.auto_create_topics_enabled: false and manage topics via IaC/ACL.")

    # RP-010: Audit logging disabled
    if rp.get("audit_enabled") is not True:
        add("RP-010", "MEDIUM", "CWE-778", "Broker audit logging disabled",
            "redpanda.audit_enabled is not true; authentication and ACL events are not audited.",
            "Set redpanda.audit_enabled: true in cluster/broker configuration.")

    # RP-011: Schema Registry TLS / Auth
    if sr:
        sr_tls = sr.get("schema_registry_api_tls") or []
        if not any(isinstance(x, dict) and x.get("enabled") is True for x in sr_tls):
            add("RP-011", "HIGH", "CWE-319", "Schema Registry TLS disabled",
                "schema_registry_api_tls is not enabled.",
                "Enable TLS on schema_registry_api_tls.")
        sr_eps = sr.get("schema_registry_api") or []
        if any(isinstance(x, dict) and x.get("authentication_method") in (None, "none") for x in sr_eps):
            add("RP-012", "HIGH", "CWE-306", "Schema Registry authentication disabled",
                "schema_registry_api listener has authentication_method=none/unset.",
                "Set authentication_method: http_basic or mtls.")

    # RP-013: Pandaproxy TLS
    if pp:
        pp_tls = pp.get("pandaproxy_api_tls") or []
        if not any(isinstance(x, dict) and x.get("enabled") is True for x in pp_tls):
            add("RP-013", "HIGH", "CWE-319", "HTTP Proxy (Pandaproxy) TLS disabled",
                "pandaproxy_api_tls is not enabled.",
                "Enable TLS and authentication on pandaproxy_api_tls.")

    deduction = sum(SEVERITY_WEIGHT.get(f["severity"], 0) for f in findings)
    score = max(0, 100 - deduction)
    return {
        "tool": "redpanda-yaml-broker-sec-auditor",
        "score": score,
        "risk_level": "CRITICAL" if score < 40 else ("HIGH" if score < 70 else ("MEDIUM" if score < 90 else "LOW")),
        "finding_count": len(findings),
        "findings": findings,
    }

VULNERABLE_SAMPLE = """
redpanda:
  developer_mode: true
  enable_sasl: false
  auto_create_topics_enabled: true
  audit_enabled: false
  admin:
    - address: 0.0.0.0
      port: 9644
  kafka_api:
    - address: 0.0.0.0
      port: 9092
  rpc_server:
    address: 0.0.0.0
    port: 33145
schema_registry:
  schema_registry_api:
    - address: 0.0.0.0
      port: 8081
      authentication_method: none
"""

HARDENED_SAMPLE = """
redpanda:
  developer_mode: false
  enable_sasl: true
  superusers:
    - admin_ops
  auto_create_topics_enabled: false
  audit_enabled: true
  admin:
    - address: 127.0.0.1
      port: 9644
  admin_api_tls:
    - enabled: true
      cert_file: /etc/redpanda/certs/admin.crt
      key_file: /etc/redpanda/certs/admin.key
      require_client_auth: true
  kafka_api_tls:
    - name: external
      enabled: true
      cert_file: /etc/redpanda/certs/kafka.crt
      key_file: /etc/redpanda/certs/kafka.key
      require_client_auth: true
  rpc_server_tls:
    enabled: true
    cert_file: /etc/redpanda/certs/rpc.crt
    key_file: /etc/redpanda/certs/rpc.key
    require_client_auth: true
schema_registry:
  schema_registry_api:
    - address: 127.0.0.1
      port: 8081
      authentication_method: http_basic
  schema_registry_api_tls:
    - enabled: true
      cert_file: /etc/redpanda/certs/sr.crt
      key_file: /etc/redpanda/certs/sr.key
"""

def self_test():
    v = audit_redpanda_config(_parse_yaml_fallback(VULNERABLE_SAMPLE))
    h = audit_redpanda_config(_parse_yaml_fallback(HARDENED_SAMPLE))
    assert v["finding_count"] >= 9 and v["score"] == 0, f"Expected vulnerable score 0, got {v}"
    assert h["finding_count"] == 0 and h["score"] == 100, f"Expected hardened score 100, got {h}"
    print(f"REDPANDA AUDITOR SELF-TEST PASS (vuln={v['finding_count']} findings/score={v['score']}, hardened={h['finding_count']} findings/score={h['score']})")

def main():
    ap = argparse.ArgumentParser(description="Audit Redpanda redpanda.yaml for security misconfigurations")
    ap.add_argument("config", nargs="?", help="Path to redpanda.yaml")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-test")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        ap.error("Provide a redpanda.yaml path or --self-test")
    cfg = _parse_yaml_fallback(Path(args.config).read_text(encoding="utf-8"))
    res = audit_redpanda_config(cfg)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Score: {res['score']}/100 ({res['risk_level']}) — {res['finding_count']} findings")
        for f in res["findings"]:
            print(f"  [{f['severity']}] {f['rule_id']} ({f['cwe']}): {f['title']} -> {f['remediation']}")

if __name__ == "__main__":
    main()
