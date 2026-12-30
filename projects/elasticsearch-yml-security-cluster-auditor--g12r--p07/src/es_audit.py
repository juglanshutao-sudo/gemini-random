"""Elasticsearch & OpenSearch elasticsearch.yml Security & Cluster Auditor (V2 hardened)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
import yaml


def _flatten(d: dict, prefix: str = "") -> dict[str, object]:
    out: dict[str, object] = {}
    for k, v in (d or {}).items():
        key = f"{prefix}.{k}".lower() if prefix else str(k).lower()
        if isinstance(v, dict):
            out.update(_flatten(v, key))
        else:
            out[key] = v
    return out


def _is_true(val: object) -> bool:
    return val is True or str(val).strip().lower() == "true"


def _is_false(val: object) -> bool:
    return val is False or str(val).strip().lower() == "false"


def audit_es_yaml(text: str) -> list[dict]:
    raw = yaml.safe_load(text) or {}
    if not isinstance(raw, dict):
        return [{"rule": "ELS000", "severity": "HIGH", "key": "", "message": "Invalid YAML mapping"}]
    cfg = _flatten(raw)
    findings: list[dict] = []

    def add(rule: str, sev: str, msg: str, key: str = "") -> None:
        findings.append({"rule": rule, "severity": sev, "key": key, "message": msg})

    is_opensearch = any(k.startswith("plugins.security.") for k in cfg)

    if is_opensearch:
        if _is_true(cfg.get("plugins.security.disabled", False)):
            add("ELS001", "CRITICAL", "OpenSearch plugins.security.disabled is true", "plugins.security.disabled")
        if not _is_true(cfg.get("plugins.security.ssl.http.enabled", False)):
            add("ELS002", "CRITICAL", "OpenSearch HTTP TLS (plugins.security.ssl.http.enabled) is not enabled", "plugins.security.ssl.http.enabled")
        if not _is_true(cfg.get("plugins.security.ssl.transport.enabled", False)):
            add("ELS003", "CRITICAL", "OpenSearch transport TLS (plugins.security.ssl.transport.enabled) is not enabled", "plugins.security.ssl.transport.enabled")
        if _is_false(cfg.get("plugins.security.ssl.transport.enforce_hostname_verification", True)):
            add("ELS008", "HIGH", "OpenSearch transport hostname verification is disabled", "plugins.security.ssl.transport.enforce_hostname_verification")
    else:
        if not _is_true(cfg.get("xpack.security.enabled", False)):
            add("ELS001", "CRITICAL", "xpack.security.enabled is false or missing", "xpack.security.enabled")
        if not _is_true(cfg.get("xpack.security.http.ssl.enabled", False)):
            add("ELS002", "CRITICAL", "HTTP TLS (xpack.security.http.ssl.enabled) is not enabled", "xpack.security.http.ssl.enabled")
        if not _is_true(cfg.get("xpack.security.transport.ssl.enabled", False)):
            add("ELS003", "CRITICAL", "Transport TLS (xpack.security.transport.ssl.enabled) is not enabled", "xpack.security.transport.ssl.enabled")
        for vm_key in ("xpack.security.http.ssl.verification_mode", "xpack.security.transport.ssl.verification_mode"):
            if str(cfg.get(vm_key, "")).strip().lower() == "none":
                add("ELS008", "HIGH", f"{vm_key}: none disables TLS certificate verification", vm_key)

    # ELS004: CORS wildcard / broad regex / allow-credentials
    if _is_true(cfg.get("http.cors.enabled", False)):
        orig = cfg.get("http.cors.allow-origin", "")
        origins = orig if isinstance(orig, list) else [orig]
        creds = _is_true(cfg.get("http.cors.allow-credentials", False))
        for o in origins:
            os_ = str(o).strip()
            is_wild = os_ in ("*", "/.*/", "/*/") or (os_.startswith("/") and os_.endswith("/") and ".*" in os_)
            if is_wild:
                sev = "CRITICAL" if creds else "HIGH"
                add("ELS004", sev, f"Wildcard/broad regex CORS allow-origin '{os_}' (allow-credentials={creds})", "http.cors.allow-origin")

    # ELS005: Destructive wildcard deletes
    if not _is_true(cfg.get("action.destructive_requires_name", False)):
        add("ELS005", "MEDIUM", "action.destructive_requires_name is not true; wildcard index deletion allowed", "action.destructive_requires_name")

    # ELS006: network.host / network.bind_host list-aware check when security disabled
    sec_off = any(f["rule"] == "ELS001" for f in findings)
    for nk in ("network.host", "network.bind_host"):
        if nk in cfg and sec_off:
            vals = cfg[nk] if isinstance(cfg[nk], list) else [cfg[nk]]
            for v in vals:
                if str(v).strip().lower() in ("0.0.0.0", "::", "_site_", "_global_", "_all_"):
                    add("ELS006", "CRITICAL", f"{nk} exposes non-loopback interface '{v}' without security enabled", nk)

    # ELS007: Discovery single-node
    if str(cfg.get("discovery.type", "")).strip().lower() == "single-node":
        add("ELS007", "LOW", "discovery.type=single-node disables cluster quorum/HA", "discovery.type")

    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit Elasticsearch/OpenSearch elasticsearch.yml.")
    ap.add_argument("file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    findings = audit_es_yaml(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} ({f['key']}): {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
