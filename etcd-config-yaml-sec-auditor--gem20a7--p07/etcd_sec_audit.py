#!/usr/bin/env python3
"""etcd Config YAML Security Auditor (Batch 20 P07 — V3 Hardened)."""
import argparse
import json
import sys
from pathlib import Path
import yaml


def _as_bool(val, default=False):
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        low = val.strip().lower()
        if low in ("true", "yes", "1"):
            return True
        if low in ("false", "no", "0"):
            return False
    return default


def audit_etcd(text: str):
    cfg = yaml.safe_load(text) or {}
    if not isinstance(cfg, dict):
        cfg = {}
    findings = []

    client_urls = str(cfg.get("listen-client-urls", "") or "")
    peer_urls = str(cfg.get("listen-peer-urls", "") or "")
    adv_client = str(cfg.get("advertise-client-urls", "") or "")

    if not client_urls or "http://" in client_urls or "http://" in adv_client:
        findings.append({"id": "ETC-001", "severity": "CRITICAL", "msg": "Client URLs missing or use unencrypted http:// (require https://)."})

    if not peer_urls or "http://" in peer_urls:
        findings.append({"id": "ETC-002", "severity": "HIGH", "msg": "Peer URLs missing or use unencrypted http:// (require https://)."})

    cts = cfg.get("client-transport-security") or {}
    if not isinstance(cts, dict):
        cts = {}
    if not _as_bool(cts.get("client-cert-auth"), False):
        findings.append({"id": "ETC-003", "severity": "CRITICAL", "msg": "client-transport-security.client-cert-auth is not enabled (no mTLS for clients)."})
    elif not (cts.get("cert-file") and cts.get("key-file") and cts.get("trusted-ca-file")):
        findings.append({"id": "ETC-007", "severity": "HIGH", "msg": "client-transport-security enables client-cert-auth but misses cert-file/key-file/trusted-ca-file."})

    if _as_bool(cts.get("auto-tls"), False):
        findings.append({"id": "ETC-004", "severity": "HIGH", "msg": "client-transport-security.auto-tls generates self-signed certs; disable in production."})

    pts = cfg.get("peer-transport-security") or {}
    if not isinstance(pts, dict):
        pts = {}
    if not _as_bool(pts.get("client-cert-auth"), False):
        findings.append({"id": "ETC-005", "severity": "HIGH", "msg": "peer-transport-security.client-cert-auth is not enabled (no peer mTLS)."})
    elif not (pts.get("cert-file") and pts.get("key-file") and pts.get("trusted-ca-file")):
        findings.append({"id": "ETC-008", "severity": "HIGH", "msg": "peer-transport-security enables client-cert-auth but misses cert-file/key-file/trusted-ca-file."})

    if _as_bool(pts.get("auto-tls"), False):
        findings.append({"id": "ETC-005B", "severity": "HIGH", "msg": "peer-transport-security.auto-tls is enabled; use CA-issued peer certificates."})

    for field_name, url_val in (("listen-client-urls", client_urls), ("listen-peer-urls", peer_urls)):
        if "0.0.0.0" in url_val or "[::]" in url_val:
            findings.append({"id": "ETC-006", "severity": "HIGH", "msg": f"{field_name} binds to wildcard 0.0.0.0 or [::]; restrict to private interface."})

    return findings


def self_test():
    bad = """
    listen-client-urls: http://0.0.0.0:2379
    advertise-client-urls: http://0.0.0.0:2379
    listen-peer-urls: http://[::]:2380
    client-transport-security:
      client-cert-auth: false
      auto-tls: true
    peer-transport-security:
      client-cert-auth: false
      auto-tls: true
    """
    good = """
    # Hardened etcd config
    listen-client-urls: https://10.0.1.5:2379
    advertise-client-urls: https://10.0.1.5:2379
    listen-peer-urls: https://10.0.1.5:2380
    client-transport-security:
      cert-file: /etc/etcd/server.crt
      key-file: /etc/etcd/server.key
      trusted-ca-file: /etc/etcd/ca.crt
      client-cert-auth: true
      auto-tls: "false"
    peer-transport-security:
      cert-file: /etc/etcd/peer.crt
      key-file: /etc/etcd/peer.key
      trusted-ca-file: /etc/etcd/ca.crt
      client-cert-auth: true
      auto-tls: "false"
    """
    missing_certs = """
    listen-client-urls: https://10.0.1.5:2379
    listen-peer-urls: https://10.0.1.5:2380
    client-transport-security:
      client-cert-auth: true
    peer-transport-security:
      client-cert-auth: true
    """
    f_bad = audit_etcd(bad)
    f_good = audit_etcd(good)
    f_mc = audit_etcd(missing_certs)
    assert len(f_bad) == 8, f"Expected 8 bad findings, got {f_bad}"
    assert len(f_good) == 0, f"Expected 0 good findings, got {f_good}"
    assert {f["id"] for f in f_mc} == {"ETC-007", "ETC-008"}, f"Expected ETC-007/008, got {f_mc}"
    print(json.dumps({"self_test": "PASS", "bad": len(f_bad), "good": len(f_good), "edge_cases": "PASS"}))


def main():
    ap = argparse.ArgumentParser(description="etcd config YAML security auditor")
    ap.add_argument("file", nargs="?", help="Path to etcd.conf.yml")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.print_help()
        sys.exit(2)
    findings = audit_etcd(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"file": args.file, "findings": findings}, indent=2, ensure_ascii=False))
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
