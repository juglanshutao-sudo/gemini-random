#!/usr/bin/env python3
"""Headscale Self-Hosted Tailscale Control Plane config.yaml Security Auditor."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse
import yaml

SEV_WEIGHT = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
WEAK_SECRETS = {"", "changeme", "secret", "password", "headscale", "your-client-secret", "example"}

def as_bool(val: Any, default: bool = False) -> bool:
    if isinstance(val, bool):
        return val
    if val is None or val == "":
        return default
    v = str(val).strip().lower()
    if v in ("1", "true", "yes", "on"):
        return True
    if v in ("0", "false", "no", "off"):
        return False
    return default

def is_local_host(host: str | None) -> bool:
    if not host:
        return True
    h = host.strip().lower().strip("[]")
    return h in ("localhost", "127.0.0.1", "::1")

def is_wildcard_addr(addr: str | None) -> bool:
    if not addr:
        return False
    a = str(addr).strip()
    return a.startswith("0.0.0.0:") or a.startswith("[::]:") or a.startswith(":")

def audit_config(cfg: Dict[str, Any]) -> Dict[str, object]:
    if not isinstance(cfg, dict):
        cfg = {}
    findings: List[Dict[str, str]] = []
    def add(rule: str, sev: str, key: str, msg: str, fix: str) -> None:
        findings.append({"rule": rule, "severity": sev, "key": key, "message": msg, "remediation": fix})

    # 1. server_url HTTPS
    surl = str(cfg.get("server_url", "") or "")
    if not surl:
        add("HS-001", "HIGH", "server_url", "server_url is not configured.", "Set server_url to https://hs.yourdomain.tld.")
    else:
        try:
            u = urlparse(surl)
            if u.scheme != "https" and not is_local_host(u.hostname):
                add("HS-001", "CRITICAL", "server_url",
                    f"server_url '{surl}' does not use HTTPS for non-local host.",
                    "Use https:// in server_url and terminate TLS via Let's Encrypt or reverse proxy.")
        except ValueError:
            add("HS-001", "HIGH", "server_url", "server_url is malformed.", "Fix server_url syntax.")

    # 2. gRPC insecure exposure
    grpc_insec = as_bool(cfg.get("grpc_allow_insecure"), False)
    grpc_addr = str(cfg.get("grpc_listen_addr", "127.0.0.1:50443") or "")
    if grpc_insec:
        sev = "CRITICAL" if is_wildcard_addr(grpc_addr) else "HIGH"
        add("HS-002", sev, "grpc_allow_insecure",
            f"grpc_allow_insecure=true on '{grpc_addr}' exposes administrative gRPC without TLS.",
            "Set grpc_allow_insecure: false and bind grpc_listen_addr to 127.0.0.1:50443.")

    # 3. Metrics listener exposure
    metrics_addr = str(cfg.get("metrics_listen_addr", "127.0.0.1:9090") or "")
    if is_wildcard_addr(metrics_addr):
        add("HS-003", "HIGH", "metrics_listen_addr",
            f"Prometheus metrics bound to wildcard address '{metrics_addr}'.",
            "Bind metrics_listen_addr to 127.0.0.1:9090 or internal VPN interface.")

    # 4. Noise private key path hygiene
    noise = cfg.get("noise") if isinstance(cfg.get("noise"), dict) else {}
    nkey = str(noise.get("private_key_path", "") or "")
    if not nkey or nkey.startswith("/tmp/") or nkey.startswith("/var/tmp/"):
        add("HS-004", "HIGH", "noise.private_key_path",
            f"Noise private key path is missing or placed in ephemeral /tmp ('{nkey}').",
            "Store noise.private_key_path in /var/lib/headscale/noise_private.key with mode 0600.")

    # 5. Database postgres TLS & password
    db = cfg.get("database") if isinstance(cfg.get("database"), dict) else {}
    if str(db.get("type", "")).lower() == "postgres":
        pg = db.get("postgres") if isinstance(db.get("postgres"), dict) else {}
        pg_host = str(pg.get("host", "localhost") or "localhost")
        pg_ssl = str(pg.get("ssl", "") or "").strip().lower()
        if not is_local_host(pg_host) and pg_ssl in ("", "false", "disable", "0"):
            add("HS-005", "HIGH", "database.postgres.ssl",
                f"Remote PostgreSQL host '{pg_host}' has SSL disabled or unset ('{pg_ssl or 'unset'}').",
                "Set database.postgres.ssl: require (or verify-full).")
        pg_pass = str(pg.get("pass", "") or "")
        if pg_pass.strip().lower() in WEAK_SECRETS or len(pg_pass.strip()) < 12:
            add("HS-006", "CRITICAL", "database.postgres.pass",
                "PostgreSQL password is weak, empty, or shorter than 12 characters.",
                "Set a strong random database.postgres.pass (>= 16 chars).")

    # 6. OIDC hardening
    oidc = cfg.get("oidc") if isinstance(cfg.get("oidc"), dict) else {}
    issuer = str(oidc.get("issuer", "") or "")
    if issuer:
        try:
            u = urlparse(issuer)
            if u.scheme != "https" and not is_local_host(u.hostname):
                add("HS-007", "HIGH", "oidc.issuer",
                    f"OIDC issuer '{issuer}' uses non-HTTPS scheme.",
                    "Use an https:// OIDC issuer.")
        except ValueError:
            add("HS-007", "HIGH", "oidc.issuer", "OIDC issuer URL is malformed.", "Fix oidc.issuer.")
        csec = str(oidc.get("client_secret", "") or "")
        csec_path = str(oidc.get("client_secret_path", "") or "")
        if not csec_path and (csec.strip().lower() in WEAK_SECRETS or len(csec.strip()) < 16):
            add("HS-008", "HIGH", "oidc.client_secret",
                "OIDC client_secret is weak/placeholder and client_secret_path is not used.",
                "Use oidc.client_secret_path pointing to a 0600 secret file with >= 24 chars.")
        allowed_d = oidc.get("allowed_domains") or []
        allowed_u = oidc.get("allowed_users") or []
        allowed_g = oidc.get("allowed_groups") or []
        if not allowed_d and not allowed_u and not allowed_g:
            add("HS-009", "MEDIUM", "oidc.allowed_domains",
                "OIDC has no allowed_domains, allowed_users, or allowed_groups restriction.",
                "Configure oidc.allowed_domains or oidc.allowed_groups to limit tailnet enrollment.")

    # 7. DERP URLs HTTPS check
    derp = cfg.get("derp") if isinstance(cfg.get("derp"), dict) else {}
    raw_urls = derp.get("urls")
    for durl in (raw_urls if isinstance(raw_urls, list) else []):
        if isinstance(durl, str) and durl.strip().lower().startswith("http://"):
            add("HS-010", "HIGH", "derp.urls",
                f"DERP map URL '{durl}' uses plaintext HTTP (susceptible to MITM relay injection).",
                "Use https:// for all derp.urls entries.")
            break

    # 8. ACL policy check
    policy = cfg.get("policy") if isinstance(cfg.get("policy"), dict) else {}
    if not policy.get("path") and str(policy.get("mode", "file")).lower() == "file":
        add("HS-011", "MEDIUM", "policy.path",
            "No ACL policy.path configured; default allow-all mesh traffic applies.",
            "Define a least-privilege HuJSON ACL file in policy.path or use database policy mode.")

    # 9. Log level
    log = cfg.get("log") if isinstance(cfg.get("log"), dict) else {}
    if str(log.get("level", "info")).lower() in ("debug", "trace"):
        add("HS-012", "LOW", "log.level",
            f"Verbose log.level='{log.get('level')}' may leak node keys or auth tokens.",
            "Set log.level: info or warn in production.")

    penalty = sum(SEV_WEIGHT.get(f["severity"], 0) for f in findings)
    score = max(0, 100 - penalty)
    return {
        "tool": "headscale-yaml-vpn-sec-auditor",
        "score": score,
        "status": "PASS" if score >= 80 and not any(f["severity"] == "CRITICAL" for f in findings) else "FAIL",
        "finding_count": len(findings),
        "findings": findings,
    }

def self_test() -> None:
    bad_yaml = """
server_url: http://vpn.example.com
grpc_listen_addr: 0.0.0.0:50443
grpc_allow_insecure: true
metrics_listen_addr: 0.0.0.0:9090
noise:
  private_key_path: /tmp/noise.key
database:
  type: postgres
  postgres:
    host: 10.0.0.5
    pass: headscale
    ssl: disable
oidc:
  issuer: http://idp.example.com
  client_secret: changeme
derp:
  urls:
    - http://controlplane.tailscale.com/derpmap/default
log:
  level: trace
"""
    rb = audit_config(yaml.safe_load(bad_yaml))
    rules = {f["rule"] for f in rb["findings"]}
    for must in ("HS-001", "HS-002", "HS-003", "HS-004", "HS-005", "HS-006", "HS-007", "HS-008", "HS-009", "HS-010", "HS-011", "HS-012"):
        assert must in rules, f"Missing {must}: {rules}"
    assert rb["status"] == "FAIL"

    good_yaml = """
server_url: https://vpn.example.com
grpc_listen_addr: 127.0.0.1:50443
grpc_allow_insecure: false
metrics_listen_addr: 127.0.0.1:9090
noise:
  private_key_path: /var/lib/headscale/noise_private.key
database:
  type: postgres
  postgres:
    host: db.internal.example.com
    pass: "SuperStr0ng_VPN_Db_Pass#2026!"
    ssl: verify-full
oidc:
  issuer: https://idp.example.com
  client_secret_path: /etc/headscale/oidc_secret
  allowed_domains:
    - example.com
derp:
  urls:
    - https://controlplane.tailscale.com/derpmap/default
policy:
  mode: file
  path: /etc/headscale/acl.hujson
log:
  level: info
"""
    rg = audit_config(yaml.safe_load(good_yaml))
    assert rg["finding_count"] == 0 and rg["score"] == 100 and rg["status"] == "PASS", rg
    print(f"HEADSCALE SELF-TEST PASS: bad_findings={rb['finding_count']} bad_score={rb['score']} ok_score={rg['score']}")

def main() -> None:
    ap = argparse.ArgumentParser(description="Audit Headscale config.yaml security configuration")
    ap.add_argument("yaml_file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.yaml_file:
        ap.error("Provide yaml_file or --self-test")
    try:
        cfg = yaml.safe_load(Path(args.yaml_file).read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        print(json.dumps({"tool": "headscale-yaml-vpn-sec-auditor", "status": "ERROR", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
    res = audit_config(cfg)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(0 if res["status"] == "PASS" else 1)

if __name__ == "__main__":
    main()
