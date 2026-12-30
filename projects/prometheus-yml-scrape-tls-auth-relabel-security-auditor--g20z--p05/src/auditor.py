"""Prometheus prometheus.yml Security Auditor CLI (Text/JSON/SARIF 2.1.0)."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
import yaml


def to_sarif(tool_name: str, findings: list[dict], target: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                    "message": {"text": f["message"]},
                    "locations": [{"physicalLocation": {"artifactLocation": {"uri": target}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}],
                }
                for f in findings
            ],
        }],
    }


def _is_env_ref(val: str) -> bool:
    return bool(re.match(r"^\$\{[A-Z][A-Z0-9_]*\}$", str(val).strip()))


def audit_prometheus_yml(text: str) -> list[dict]:
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        return []
    findings: list[dict] = []

    def check_http_block(cfg: dict, ctx: str):
        if not isinstance(cfg, dict):
            return
        tls = cfg.get("tls_config")
        if isinstance(tls, dict) and tls.get("insecure_skip_verify") is True:
            findings.append({"rule_id": "PROM-TLS-001", "severity": "HIGH", "line": 1,
                             "message": f"{ctx}: tls_config.insecure_skip_verify=true disables TLS certificate verification."})
        ba = cfg.get("basic_auth")
        if isinstance(ba, dict) and ba.get("password") and not _is_env_ref(ba["password"]):
            findings.append({"rule_id": "PROM-CRED-001", "severity": "HIGH", "line": 1,
                             "message": f"{ctx}: plaintext basic_auth.password found (use password_file instead)."})
        if cfg.get("bearer_token") and not _is_env_ref(cfg["bearer_token"]):
            findings.append({"rule_id": "PROM-CRED-002", "severity": "HIGH", "line": 1,
                             "message": f"{ctx}: plaintext bearer_token found (use bearer_token_file / authorization.credentials_file)."})
        authz = cfg.get("authorization")
        if isinstance(authz, dict) and authz.get("credentials") and not _is_env_ref(authz["credentials"]):
            findings.append({"rule_id": "PROM-CRED-003", "severity": "HIGH", "line": 1,
                             "message": f"{ctx}: plaintext authorization.credentials found (use credentials_file)."})
        oauth2 = cfg.get("oauth2")
        if isinstance(oauth2, dict) and oauth2.get("client_secret") and not _is_env_ref(oauth2["client_secret"]):
            findings.append({"rule_id": "PROM-CRED-004", "severity": "CRITICAL", "line": 1,
                             "message": f"{ctx}: plaintext oauth2.client_secret found (use client_secret_file; cf. CVE-2026-42151)."})

    for idx, sc in enumerate(data.get("scrape_configs") or []):
        if not isinstance(sc, dict):
            continue
        job = sc.get("job_name", f"job_{idx}")
        check_http_block(sc, f"scrape_configs[{job}]")
        if str(sc.get("scheme", "http")).lower() == "http":
            # Warn if scraping non-localhost static targets over http
            for st in (sc.get("static_configs") or []):
                if isinstance(st, dict):
                    for tgt in (st.get("targets") or []):
                        tstr = str(tgt).lower()
                        if not tstr.startswith(("localhost:", "127.0.0.1:", "[::1]:")):
                            findings.append({"rule_id": "PROM-TLS-002", "severity": "MEDIUM", "line": 1,
                                             "message": f"scrape_configs[{job}]: scrapes non-local target '{tgt}' over plaintext HTTP."})
                            break

    for idx, rw in enumerate(data.get("remote_write") or []):
        if not isinstance(rw, dict):
            continue
        ctx = f"remote_write[{idx}]"
        check_http_block(rw, ctx)
        url = str(rw.get("url", ""))
        if url.lower().startswith("http://"):
            findings.append({"rule_id": "PROM-RW-001", "severity": "HIGH", "line": 1,
                             "message": f"{ctx}: remote_write url uses plaintext http:// ({url})."})
        if not any(k in rw for k in ("basic_auth", "bearer_token", "bearer_token_file", "authorization", "oauth2", "sigv4", "azuread", "tls_config")):
            findings.append({"rule_id": "PROM-RW-002", "severity": "MEDIUM", "line": 1,
                             "message": f"{ctx}: remote_write has no authentication or mTLS configured."})

    for idx, rr in enumerate(data.get("remote_read") or []):
        if not isinstance(rr, dict):
            continue
        ctx = f"remote_read[{idx}]"
        check_http_block(rr, ctx)
        if str(rr.get("url", "")).lower().startswith("http://"):
            findings.append({"rule_id": "PROM-RR-001", "severity": "HIGH", "line": 1,
                             "message": f"{ctx}: remote_read url uses plaintext http://."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="Prometheus prometheus.yml Security Auditor")
    ap.add_argument("path")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    args = ap.parse_args()
    findings = audit_prometheus_yml(Path(args.path).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("prometheus-yml-auditor", findings, args.path), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']}: {f['message']}")


if __name__ == "__main__":
    main()
