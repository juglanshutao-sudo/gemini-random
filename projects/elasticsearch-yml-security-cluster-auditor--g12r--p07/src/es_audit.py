"""Offline Elasticsearch / OpenSearch elasticsearch.yml Security & Cluster Auditor CLI."""
import argparse
import json
import sys
from pathlib import Path
import yaml


def _flatten(d, prefix=""):
    out = {}
    if not isinstance(d, dict):
        return out
    for k, v in d.items():
        nk = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict):
            out.update(_flatten(v, nk))
        else:
            out[nk] = v
    return out


def _as_bool(v, default=False):
    if v is None:
        return default
    if isinstance(v, bool):
        return v
    s = str(v).strip().lower()
    if s in ("true", "yes", "1"):
        return True
    if s in ("false", "no", "0"):
        return False
    return default


def audit_elasticsearch_text(text):
    findings = []
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        return [{"rule": "ELS000", "severity": "HIGH", "message": f"Invalid YAML syntax: {exc}"}]
    if not isinstance(raw, dict):
        return [{"rule": "ELS000", "severity": "HIGH", "message": "Empty or non-mapping elasticsearch.yml"}]

    cfg = _flatten(raw)

    # ELS001: xpack.security.enabled: false
    if not _as_bool(cfg.get("xpack.security.enabled"), default=False):
        findings.append({
            "rule": "ELS001",
            "severity": "CRITICAL",
            "message": "xpack.security.enabled is false or unset; cluster authentication/RBAC is disabled.",
        })

    # ELS002: HTTP SSL disabled
    if not _as_bool(cfg.get("xpack.security.http.ssl.enabled"), default=False):
        findings.append({
            "rule": "ELS002",
            "severity": "HIGH",
            "message": "xpack.security.http.ssl.enabled is not true; REST API traffic is unencrypted.",
        })

    # ELS003: Transport SSL disabled
    if not _as_bool(cfg.get("xpack.security.transport.ssl.enabled"), default=False):
        findings.append({
            "rule": "ELS003",
            "severity": "HIGH",
            "message": "xpack.security.transport.ssl.enabled is not true; inter-node cluster traffic is unencrypted.",
        })

    # ELS004: Wildcard CORS with allow-credentials or open *
    if _as_bool(cfg.get("http.cors.enabled"), default=False):
        origin = str(cfg.get("http.cors.allow-origin", "")).strip()
        if origin in ("*", "/.*/"):
            findings.append({
                "rule": "ELS004",
                "severity": "HIGH",
                "message": f"http.cors.allow-origin is wildcard '{origin}'; restrict to trusted origins.",
            })

    # ELS005: action.destructive_requires_name not true
    if not _as_bool(cfg.get("action.destructive_requires_name"), default=False):
        findings.append({
            "rule": "ELS005",
            "severity": "MEDIUM",
            "message": "action.destructive_requires_name is not true; wildcard DELETE /* can wipe all indices.",
        })

    # ELS006: discovery.type: single-node with public network.host
    net_host = str(cfg.get("network.host", "127.0.0.1")).strip()
    if str(cfg.get("discovery.type", "")).lower() == "single-node" and net_host in ("0.0.0.0", "_site_", "_global_"):
        findings.append({
            "rule": "ELS006",
            "severity": "MEDIUM",
            "message": f"discovery.type: single-node bypasses bootstrap security checks while binding network.host={net_host}.",
        })

    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description="Elasticsearch elasticsearch.yml Security Auditor")
    parser.add_argument("file")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    findings = audit_elasticsearch_text(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']}: {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
