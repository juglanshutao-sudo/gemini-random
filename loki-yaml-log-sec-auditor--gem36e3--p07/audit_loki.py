#!/usr/bin/env python3
"""Static security auditor for Grafana Loki YAML configuration."""
import json, re, sys
from pathlib import Path

ENV_REF_RE = re.compile(r"^\$\{[A-Z0-9_]+\}$")

def strip_comment(line: str) -> str:
    out, quote = [], None
    for i, ch in enumerate(line):
        if quote:
            out.append(ch)
            if ch == quote and (i == 0 or line[i - 1] != "\\"):
                quote = None
        else:
            if ch in ("'", '"'):
                quote = ch; out.append(ch)
            elif ch == "#" and (i == 0 or line[i - 1].isspace()):
                break
            else:
                out.append(ch)
    return "".join(out).rstrip()

def kv_scan(text: str) -> list:
    items = []
    for raw in text.splitlines():
        line = strip_comment(raw)
        if not line.strip():
            continue
        m = re.match(r"^\s*([a-zA-Z0-9_.-]+)\s*:\s*(.*)$", line)
        if m:
            items.append((m.group(1), m.group(2).strip().strip('"').strip("'")))
    return items

def audit(text: str) -> list:
    pairs = kv_scan(text)
    d = {}
    for k, v in pairs:
        d.setdefault(k, []).append(v)
    findings = []
    def add(rule, sev, msg):
        findings.append({"rule": rule, "severity": sev, "message": msg})

    if d.get("auth_enabled", ["false"])[-1].lower() != "true":
        add("LOKI-AUTH-01", "HIGH", "auth_enabled is false (multi-tenant isolation disabled)")
    if d.get("http_listen_address", [""])[-1] in ("0.0.0.0", "::"):
        add("LOKI-NET-01", "MEDIUM", "http_listen_address binds all interfaces")
    cert_vals = [v for v in d.get("cert_file", []) if v]
    if not cert_vals:
        add("LOKI-TLS-01", "HIGH", "No non-empty TLS cert_file configuration detected")
    if any(v.lower() == "true" for v in d.get("insecure", [])):
        add("LOKI-TLS-02", "HIGH", "S3/storage insecure=true disables TLS verification")
    an_vals = d.get("analytics.reporting_enabled", []) + d.get("reporting_enabled", [])
    if not an_vals or any(v.lower() != "false" for v in an_vals):
        add("LOKI-PRIV-01", "LOW", "Usage analytics reporting_enabled is missing or not explicitly false")
    for sec in ("secret_access_key", "access_key_id", "password"):
        for val in d.get(sec, []):
            if val and not ENV_REF_RE.match(val):
                add("LOKI-SEC-01", "CRITICAL", f"{sec} contains a hardcoded credential instead of ${{ENV_VAR}}")
    if d.get("reject_old_samples", ["false"])[-1].lower() != "true":
        add("LOKI-DOS-01", "MEDIUM", "reject_old_samples is not true (ingestion flooding risk)")
    return findings

INSECURE = """
auth_enabled: false
server:
  http_listen_address: 0.0.0.0
storage_config:
  aws:
    insecure: true
    access_key_id: AKIAIOSFODNN7EXAMPLE
    secret_access_key: wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
limits_config:
  reject_old_samples: false
analytics:
  reporting_enabled: true
"""

HARDENED = """
auth_enabled: true
server:
  http_listen_address: 127.0.0.1
  http_tls_config:
    cert_file: /etc/loki/tls.crt
    key_file: /etc/loki/tls.key
storage_config:
  aws:
    insecure: false
    access_key_id: ${LOKI_S3_KEY_ID}
    secret_access_key: ${LOKI_S3_SECRET}
limits_config:
  reject_old_samples: true
analytics:
  reporting_enabled: false
"""

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        fb, fg = audit(INSECURE), audit(HARDENED)
        assert len(fb) >= 6, f"Expected >=6 findings, got {fb}"
        assert len(fg) == 0, f"Expected 0 findings, got {fg}"
        print(f"[PASS] loki.yaml auditor self-test: insecure={len(fb)}, hardened={len(fg)}")
        sys.exit(0)
    if len(sys.argv) < 2:
        print("Usage: audit_loki.py <loki.yaml> | --self-test")
        sys.exit(2)
    print(json.dumps(audit(Path(sys.argv[1]).read_text(encoding="utf-8")), indent=2, ensure_ascii=False))
