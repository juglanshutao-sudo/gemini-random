"""Prometheus prometheus.yml Security Auditor CLI (Text/JSON/SARIF 2.1.0, V2)."""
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
            "tool": {"driver": {"name": tool_name, "version": "2.0.0"}},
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


def _is_env_ref(val) -> bool:
    return bool(re.match(r"^\$\{[A-Z][A-Z0-9_]*\}$", str(val).strip()))


def _is_truthy(val) -> bool:
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in ("true", "1", "yes", "on")


def _has_mtls(tls_cfg) -> bool:
    return isinstance(tls_cfg, dict) and bool(tls_cfg.get("cert_file") and tls_cfg.get("key_file"))


def audit_prometheus_yml(text: str) -> list[dict]:
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        return []
    findings: list[dict] = []

    def check_http_block(cfg: dict, ctx: str):
        if not isinstance(cfg, dict):
            return
        tls = cfg.get("tls_config")
        if isinstance(tls, dict) and _is_truthy(tls.get("insecure_skip_verify", False)):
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

    def check_relabel_list(relabels, ctx: str):
        for ridx, rc in enumerate(relabels or []):
            if not isinstance(rc, dict):
                continue
            tl = str(rc.get("target_label", "")).strip()
            repl = str(rc.get("replacement", "")).strip().lower()
            if tl == "__scheme__" and repl == "http":
                findings.append({"rule_id": "PROM-RELABEL-001", "severity": "HIGH", "line": 1,
                                 "message": f"{ctx}.relabel[{ridx}]: forces __scheme__ downgrade to plaintext http."})
            if tl == "__address__" and ("169.254.169.254" in repl or "metadata.google.internal" in repl):
                findings.append({"rule_id": "PROM-RELABEL-002", "severity": "CRITICAL", "line": 1,
                                 "message": f"{ctx}.relabel[{ridx}]: rewrites __address__ to cloud metadata endpoint ({repl})."})

    for idx, sc in enumerate(data.get("scrape_configs") or []):
        if not isinstance(sc, dict):
            continue
        job = sc.get("job_name", f"job_{idx}")
        ctx = f"scrape_configs[{job}]"
        check_http_block(sc, ctx)
        check_relabel_list(sc.get("relabel_configs"), ctx)
        check_relabel_list(sc.get("metric_relabel_configs"), ctx)
        for hidx, hsd in enumerate(sc.get("http_sd_configs") or []):
            if isinstance(hsd, dict):
                check_http_block(hsd, f"{ctx}.http_sd_configs[{hidx}]")
                if str(hsd.get("url", "")).strip().lower().startswith("http://"):
                    findings.append({"rule_id": "PROM-SD-001", "severity": "HIGH", "line": 1,
                                     "message": f"{ctx}.http_sd_configs[{hidx}]: uses plaintext http:// for service discovery."})
        if str(sc.get("scheme", "http")).strip().lower() == "http":
            flagged = False
            for st in (sc.get("static_configs") or []):
                if isinstance(st, dict) and not flagged:
                    for tgt in (st.get("targets") or []):
                        tstr = str(tgt).strip().lower()
                        if not tstr.startswith(("localhost:", "127.0.0.1:", "[::1]:")):
                            findings.append({"rule_id": "PROM-TLS-002", "severity": "MEDIUM", "line": 1,
                                             "message": f"{ctx}: scrapes non-local target '{tstr}' over plaintext HTTP."})
                            flagged = True
                            break

    for idx, rw in enumerate(data.get("remote_write") or []):
        if not isinstance(rw, dict):
            continue
        ctx = f"remote_write[{idx}]"
        check_http_block(rw, ctx)
        url = str(rw.get("url", "")).strip()
        if url.lower().startswith("http://"):
            findings.append({"rule_id": "PROM-RW-001", "severity": "HIGH", "line": 1,
                             "message": f"{ctx}: remote_write url uses plaintext http:// ({url})."})
        has_auth = any(bool(rw.get(k)) for k in ("basic_auth", "bearer_token", "bearer_token_file", "authorization", "oauth2", "sigv4", "azuread"))
        if not has_auth and not _has_mtls(rw.get("tls_config")):
            findings.append({"rule_id": "PROM-RW-002", "severity": "MEDIUM", "line": 1,
                             "message": f"{ctx}: remote_write has no authentication or mTLS (cert_file+key_file) configured."})

    for idx, rr in enumerate(data.get("remote_read") or []):
        if not isinstance(rr, dict):
            continue
        ctx = f"remote_read[{idx}]"
        check_http_block(rr, ctx)
        if str(rr.get("url", "")).strip().lower().startswith("http://"):
            findings.append({"rule_id": "PROM-RR-001", "severity": "HIGH", "line": 1,
                             "message": f"{ctx}: remote_read url uses plaintext http://."})

    alerting = data.get("alerting")
    if isinstance(alerting, dict):
        for aidx, am in enumerate(alerting.get("alertmanagers") or []):
            if isinstance(am, dict):
                check_http_block(am, f"alerting.alertmanagers[{aidx}]")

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
