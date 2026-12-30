#!/usr/bin/env python3
"""Elasticsearch elasticsearch.yml Security Auditor (Batch 20 P06 — V3 Hardened)."""
import argparse
import json
import sys
from pathlib import Path
import yaml

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1", "[::1]", "_local_"}


def flatten_yaml(obj, prefix=""):
    out = {}
    if not isinstance(obj, dict):
        return out
    for k, v in obj.items():
        key = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict):
            out.update(flatten_yaml(v, key))
        else:
            out[key] = v
    return out


def _as_bool(val, default=None):
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        low = val.strip().lower()
        if low in ("true", "yes", "1"):
            return True
        if low in ("false", "no", "0"):
            return False
    return default


def audit_es_yml(text: str):
    data = yaml.safe_load(text) or {}
    cfg = flatten_yaml(data)
    findings = []

    sec_enabled = _as_bool(cfg.get("xpack.security.enabled"), default=None)
    if sec_enabled is not True:
        findings.append({"id": "ES-001", "severity": "CRITICAL", "msg": "xpack.security.enabled is missing or disabled (must be explicitly true)."})

    if _as_bool(cfg.get("xpack.security.http.ssl.enabled"), default=False) is not True:
        findings.append({"id": "ES-002", "severity": "HIGH", "msg": "HTTP TLS (xpack.security.http.ssl.enabled) is not enabled."})

    if _as_bool(cfg.get("xpack.security.transport.ssl.enabled"), default=False) is not True:
        findings.append({"id": "ES-003", "severity": "HIGH", "msg": "Transport layer TLS (xpack.security.transport.ssl.enabled) is not enabled."})

    net_host = cfg.get("network.host")
    if net_host is not None:
        hosts = net_host if isinstance(net_host, list) else [net_host]
        exposed = [str(h).strip() for h in hosts if str(h).strip() not in LOOPBACK_HOSTS]
        if exposed:
            findings.append({"id": "ES-004", "severity": "CRITICAL", "msg": f"network.host exposes non-loopback interface(s): {', '.join(exposed)}."})

    cors_origin = str(cfg.get("http.cors.allow-origin", "")).strip()
    if cors_origin in ("*", "/.*/", "/^.*$/", "/.+/", "/^.+$/"):
        findings.append({"id": "ES-005", "severity": "HIGH", "msg": f"Wildcard CORS allow-origin ({cors_origin}) enables cross-origin data exfiltration."})

    if _as_bool(cfg.get("xpack.security.authc.anonymous.enabled"), default=False) is True:
        findings.append({"id": "ES-006", "severity": "CRITICAL", "msg": "Anonymous authentication is enabled."})

    reindex_wl = cfg.get("reindex.remote.whitelist")
    if reindex_wl is not None:
        wl_list = reindex_wl if isinstance(reindex_wl, list) else [str(reindex_wl)]
        if any("*" in str(x) for x in wl_list):
            findings.append({"id": "ES-007", "severity": "HIGH", "msg": "Wildcard in reindex.remote.whitelist permits SSRF/untrusted remote reindexing."})

    return findings


def self_test():
    bad = """
    xpack.security.enabled: false
    xpack.security.http.ssl.enabled: false
    xpack.security.transport.ssl.enabled: false
    network.host: 0.0.0.0
    http.cors.enabled: true
    http.cors.allow-origin: "/^.*$/"
    xpack.security.authc.anonymous.enabled: true
    reindex.remote.whitelist: "*:*"
    """
    good = """
    # Hardened Elasticsearch config
    xpack:
      security:
        enabled: true
        http:
          ssl:
            enabled: true
        transport:
          ssl:
            enabled: true
    network.host: 127.0.0.1
    http.cors.allow-origin: "https://kibana.internal"
    """
    omitted_sec = "network.host: '[::]'\n"
    f_bad = audit_es_yml(bad)
    f_good = audit_es_yml(good)
    f_omit = audit_es_yml(omitted_sec)
    assert len(f_bad) == 7, f"Expected 7 bad findings, got {f_bad}"
    assert len(f_good) == 0, f"Expected 0 good findings, got {f_good}"
    assert {"ES-001", "ES-004"}.issubset({f["id"] for f in f_omit}), f"Missed omitted sec or [::]: {f_omit}"
    print(json.dumps({"self_test": "PASS", "bad": len(f_bad), "good": len(f_good), "edge_cases": "PASS"}))


def main():
    ap = argparse.ArgumentParser(description="Elasticsearch elasticsearch.yml security auditor")
    ap.add_argument("file", nargs="?", help="Path to elasticsearch.yml")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.print_help()
        sys.exit(2)
    findings = audit_es_yml(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"file": args.file, "findings": findings}, indent=2, ensure_ascii=False))
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
