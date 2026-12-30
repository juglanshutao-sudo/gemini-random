"""Offline Grafana Loki loki-config.yaml Security Auditor (V2 Red-Team Hardened)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

import yaml

RULE_CATALOG = {
    "LOKI-AUTH-001": "auth_enabled is false or omitted (tenant isolation disabled).",
    "LOKI-TLS-001": "HTTP or gRPC server listener lacks valid cert_file/key_file TLS config.",
    "LOKI-LIMIT-001": "limits_config disables reject_old_samples or sets excessive/zero ingestion_rate_mb.",
    "LOKI-CRED-001": "Plaintext or fallback-default secret hardcoded in YAML.",
    "LOKI-RET-001": "compactor.retention_enabled is false.",
}


def _as_bool(v: Any, default: bool | None = None) -> bool | None:
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        s = v.strip().lower()
        if s in ("true", "yes", "on", "1"):
            return True
        if s in ("false", "no", "off", "0"):
            return False
    return default


def _is_env_ref_only(val: str) -> bool:
    return bool(re.fullmatch(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}", val.strip()))


def _valid_tls(cfg: Any) -> bool:
    if not isinstance(cfg, dict):
        return False
    if _as_bool(cfg.get("insecure_skip_verify")) is True:
        return False
    return bool(str(cfg.get("cert_file", "")).strip()) and bool(str(cfg.get("key_file", "")).strip())


def audit_loki_yaml(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    data = yaml.safe_load(text) or {}
    if not isinstance(data, dict):
        return [{"rule_id": "LOKI-AUTH-001", "severity": "HIGH", "line": 1, "message": "Invalid YAML mapping root."}]

    if _as_bool(data.get("auth_enabled")) is False:
        findings.append({"rule_id": "LOKI-AUTH-001", "severity": "CRITICAL", "line": 1,
                         "message": "auth_enabled is false (tenant isolation disabled)."})

    srv = data.get("server") or {}
    if isinstance(srv, dict):
        if not _valid_tls(srv.get("http_tls_config")) or not _valid_tls(srv.get("grpc_tls_config")):
            findings.append({"rule_id": "LOKI-TLS-001", "severity": "HIGH", "line": 1,
                             "message": "Missing valid server.http_tls_config or server.grpc_tls_config cert_file/key_file."})

    lim = data.get("limits_config") or {}
    if isinstance(lim, dict):
        if _as_bool(lim.get("reject_old_samples")) is False:
            findings.append({"rule_id": "LOKI-LIMIT-001", "severity": "MEDIUM", "line": 1,
                             "message": "limits_config.reject_old_samples is false."})
        rate_raw = lim.get("ingestion_rate_mb")
        if rate_raw is not None:
            try:
                rate = float(str(rate_raw).strip())
                if rate == 0 or rate > 256:
                    findings.append({"rule_id": "LOKI-LIMIT-001", "severity": "MEDIUM", "line": 1,
                                     "message": f"Unsafe ingestion_rate_mb={rate}; risk of unbounded OOM/DoS."})
            except ValueError:
                pass

    comp = data.get("compactor") or {}
    if isinstance(comp, dict) and _as_bool(comp.get("retention_enabled")) is False:
        findings.append({"rule_id": "LOKI-RET-001", "severity": "LOW", "line": 1,
                         "message": "compactor.retention_enabled is false."})

    for idx, raw in enumerate(text.splitlines(), 1):
        m = re.match(r"^\s*(secret_access_key|access_key_id|password|bearer_token)\s*:\s*(.+?)\s*$", raw, re.IGNORECASE)
        if m:
            val = m.group(2).strip().strip('"').strip("'")
            if val and not _is_env_ref_only(val):
                findings.append({"rule_id": "LOKI-CRED-001", "severity": "CRITICAL", "line": idx,
                                 "message": f"Hardcoded or fallback-default '{m.group(1)}' in Loki YAML."})

    return findings

def to_sarif(findings: List[Dict[str, Any]], target: str, tool_name: str = "security-auditor") -> Dict[str, Any]:
    return {
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "rules": [{"id": k, "shortDescription": {"text": v}} for k, v in RULE_CATALOG.items()]}},
            "results": [{"ruleId": f["rule_id"], "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                         "message": {"text": f["message"]},
                         "locations": [{"physicalLocation": {"artifactLocation": {"uri": target}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}]} for f in findings],
        }],
    }


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit Grafana Loki YAML security.")
    ap.add_argument("config", type=Path)
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    args = ap.parse_args(argv)
    findings = audit_loki_yaml(args.config.read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(findings, str(args.config), "loki-yaml-security-auditor"), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']}: {f['message']}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
