"""Offline Grafana Loki loki-config.yaml Security Auditor (V1)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

import yaml

RULE_CATALOG = {
    "LOKI-AUTH-001": "auth_enabled is false (multi-tenant X-Scope-OrgID isolation disabled).",
    "LOKI-TLS-001": "HTTP or gRPC server listener lacks TLS configuration (http_tls_config / grpc_tls_config).",
    "LOKI-LIMIT-001": "limits_config disables reject_old_samples or sets unbounded ingestion_rate_mb.",
    "LOKI-CRED-001": "Plaintext object-store secret_access_key / password hardcoded in YAML.",
    "LOKI-RET-001": "compactor.retention_enabled is false or missing retention_period.",
}


def audit_loki_yaml(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    data = yaml.safe_load(text) or {}
    if not isinstance(data, dict):
        return [{"rule_id": "LOKI-AUTH-001", "severity": "HIGH", "line": 1, "message": "Invalid YAML mapping root."}]

    if data.get("auth_enabled") is False:
        findings.append({"rule_id": "LOKI-AUTH-001", "severity": "CRITICAL", "line": 1,
                         "message": "auth_enabled: false disables tenant isolation."})

    srv = data.get("server") or {}
    if isinstance(srv, dict):
        if not srv.get("http_tls_config") or not srv.get("grpc_tls_config"):
            findings.append({"rule_id": "LOKI-TLS-001", "severity": "HIGH", "line": 1,
                             "message": "Missing server.http_tls_config or server.grpc_tls_config."})

    lim = data.get("limits_config") or {}
    if isinstance(lim, dict):
        if lim.get("reject_old_samples") is False:
            findings.append({"rule_id": "LOKI-LIMIT-001", "severity": "MEDIUM", "line": 1,
                             "message": "limits_config.reject_old_samples is false."})
        rate = lim.get("ingestion_rate_mb")
        if isinstance(rate, (int, float)) and rate > 256:
            findings.append({"rule_id": "LOKI-LIMIT-001", "severity": "MEDIUM", "line": 1,
                             "message": f"Excessive ingestion_rate_mb={rate}; risk of OOM/DoS."})

    comp = data.get("compactor") or {}
    if isinstance(comp, dict) and comp.get("retention_enabled") is False:
        findings.append({"rule_id": "LOKI-RET-001", "severity": "LOW", "line": 1,
                         "message": "compactor.retention_enabled is false."})

    # Plaintext secret scan
    for idx, raw in enumerate(text.splitlines(), 1):
        m = re.match(r"^\s*(secret_access_key|access_key_id|password|bearer_token)\s*:\s*[\"']?([^\"'#\s]+)[\"']?", raw, re.IGNORECASE)
        if m and not m.group(2).startswith("${"):
            findings.append({"rule_id": "LOKI-CRED-001", "severity": "CRITICAL", "line": idx,
                             "message": f"Hardcoded plaintext '{m.group(1)}' in Loki YAML."})

    return findings


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit Grafana Loki YAML security.")
    ap.add_argument("config", type=Path)
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args(argv)
    findings = audit_loki_yaml(args.config.read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']}: {f['message']}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
