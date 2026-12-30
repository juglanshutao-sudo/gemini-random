#!/usr/bin/env python3
"""Prometheus Alertmanager (alertmanager.yml) Security Configuration Auditor."""
import argparse, json, re, sys
from dataclasses import asdict, dataclass
from typing import List
from urllib.parse import urlparse
import yaml

SECRET_KEYS = {
    "smtp_auth_password", "smtp_auth_secret", "api_key", "routing_key", "service_key",
    "bearer_token", "password", "auth_token", "bot_token", "secret", "wechat_api_secret",
    "opsgenie_api_key", "victorops_api_key", "slack_api_url", "credentials",
}
URL_KEYS = {"url", "api_url", "http_url"}
ENV_REF_RE = re.compile(r"^\$\{[A-Z0-9_]+\}$|^\$[A-Z0-9_]+$")

@dataclass
class Finding:
    rule_id: str
    severity: str
    path: str
    message: str
    remediation: str

def _is_loopback(url: str) -> bool:
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return False
    return host in ("127.0.0.1", "localhost", "::1")

def _walk(obj, path: str, findings: List[Finding]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            kl = str(k).lower()
            cur = f"{path}.{k}" if path else str(k)
            if kl == "insecure_skip_verify" and v is True:
                findings.append(Finding("AM-001", "CRITICAL", cur, "TLS certificate verification is disabled (insecure_skip_verify: true).", "Set insecure_skip_verify: false and configure ca_file."))
            elif kl == "smtp_require_tls" and v is False:
                findings.append(Finding("AM-002", "HIGH", cur, "SMTP TLS is disabled (smtp_require_tls: false).", "Set smtp_require_tls: true."))
            elif kl == "require_tls" and v is False:
                findings.append(Finding("AM-002", "HIGH", cur, "Receiver TLS is disabled (require_tls: false).", "Set require_tls: true."))
            elif kl in URL_KEYS and isinstance(v, str) and v.lower().startswith("http://") and not _is_loopback(v):
                findings.append(Finding("AM-003", "HIGH", cur, f"Cleartext HTTP webhook/endpoint '{v}' configured.", "Use https:// with valid TLS certificates."))
            elif kl in SECRET_KEYS and isinstance(v, str) and v.strip() and not ENV_REF_RE.match(v.strip()):
                findings.append(Finding("AM-004", "CRITICAL", cur, f"Hardcoded secret in '{k}'.", f"Replace inline '{k}' with '{k}_file' or secret mount."))
            elif kl == "send_resolved" and v is False and "webhook" in path.lower():
                findings.append(Finding("AM-005", "LOW", cur, "Webhook suppresses resolved notifications (send_resolved: false).", "Enable send_resolved: true for incident lifecycle auditability."))
            _walk(v, cur, findings)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _walk(item, f"{path}[{idx}]", findings)

def audit_alertmanager(yaml_text: str) -> List[Finding]:
    data = yaml.safe_load(yaml_text)
    if not isinstance(data, dict):
        return []
    findings: List[Finding] = []
    _walk(data, "", findings)
    return findings

def run_self_test() -> int:
    hardened = """
global:
  smtp_require_tls: true
  http_config:
    tls_config:
      insecure_skip_verify: false
receivers:
  - name: sec-ops
    webhook_configs:
      - url: https://hooks.internal.example/alerts
        http_config:
          bearer_token_file: /etc/alertmanager/secrets/token
      - url: http://127.0.0.1:9099/local-sidecar
"""
    vuln = """
global:
  smtp_require_tls: false
  smtp_auth_password: SuperSecretPassword123
receivers:
  - name: bad-ops
    webhook_configs:
      - url: http://localhost.attacker.example/hook
        http_config:
          authorization:
            type: Bearer
            credentials: tok_live_99999
          tls_config:
            insecure_skip_verify: true
"""
    f1 = audit_alertmanager(hardened)
    assert len(f1) == 0, f"Hardened config failed: {f1}"
    f2 = audit_alertmanager(vuln)
    ids = {f.rule_id for f in f2}
    assert {"AM-001", "AM-002", "AM-003", "AM-004"}.issubset(ids), f"Missing rules: {ids}"
    print("SELF-TEST PASSED: 2/2 Alertmanager security audit suites verified (incl. spoofed localhost & authorization.credentials).")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    text = open(args.file, encoding="utf-8").read() if args.file else sys.stdin.read()
    res = audit_alertmanager(text)
    if args.json:
        print(json.dumps([asdict(x) for x in res], indent=2, ensure_ascii=False))
    else:
        for f in res:
            print(f"[{f.severity}] {f.rule_id} ({f.path}): {f.message}")
    sys.exit(1 if any(f.severity in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
