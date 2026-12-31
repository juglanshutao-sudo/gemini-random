#!/usr/bin/env python3
"""Gatus Self-Hosted Status Page config.yaml Security Auditor (v1.0).

Audits Gatus YAML configurations for weak/missing Basic Auth, unauthenticated
/metrics exposure, TLS verification bypass (client.insecure: true), cloud
metadata SSRF endpoints, unencrypted alerting webhooks, and weak DB credentials.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import unquote, urlparse

import yaml

WEAK = {"", "admin", "password", "changeme", "gatus", "123456", "secret", "default", "status"}
SSRF_HOSTS = {"169.254.169.254", "metadata.google.internal", "169.254.170.2", "fd00:ec2::254"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    path: str
    message: str
    remediation: str


def _is_loopback(host: str) -> bool:
    return (host or "").lower().strip("[]") in {"localhost", "127.0.0.1", "::1"}


def _is_weak(val: str, min_len: int = 16) -> bool:
    s = str(val or "").strip()
    return s.lower() in WEAK or len(s) < min_len or len(set(s)) < 6


def audit_config(cfg: Dict[str, Any]) -> List[Finding]:
    findings: List[Finding] = []
    if not isinstance(cfg, dict):
        return [Finding("GAT-INVALID", "CRITICAL", "$", "Config root must be a YAML mapping.", "Provide a valid Gatus YAML config.")]

    # 1. Security / Auth
    sec = cfg.get("security") or {}
    basic = sec.get("basic") if isinstance(sec, dict) else None
    oidc = sec.get("oidc") if isinstance(sec, dict) else None
    has_auth = bool((isinstance(basic, dict) and basic.get('username') and (basic.get('password-bcrypt-base64') or basic.get('password'))) or (isinstance(oidc, dict) and oidc.get('issuer-url') and oidc.get('client-id')))
    if isinstance(basic, dict):
        pw = str(basic.get("password-bcrypt-base64") or basic.get("password") or "")
        if "password" in basic and "password-bcrypt-base64" not in basic:
            findings.append(Finding(
                "GAT-BASIC-PLAINTEXT", "HIGH", "security.basic.password",
                "Basic auth uses plaintext password instead of password-bcrypt-base64.",
                "Hash the password with bcrypt + base64 and use password-bcrypt-base64.",
            ))
        if _is_weak(pw, 16):
            findings.append(Finding(
                "GAT-BASIC-WEAK", "CRITICAL", "security.basic",
                "Basic auth password is missing or weak.",
                "Use a strong 16+ char bcrypt-hashed password.",
            ))

    # 2. Unauthenticated /metrics
    if cfg.get("metrics") is True and not has_auth:
        findings.append(Finding(
            "GAT-METRICS-OPEN", "MEDIUM", "metrics",
            "Prometheus /metrics endpoint is enabled without security.basic or security.oidc.",
            "Enable authentication or restrict /metrics at the reverse proxy.",
        ))

    # 3. Web listen address check
    web = cfg.get("web") or {}
    if isinstance(web, dict):
        addr = str(web.get("address", "0.0.0.0")).strip()
        if addr in {"0.0.0.0", "::", ""} and not has_auth and cfg.get("metrics") is True:
            findings.append(Finding(
                "GAT-BIND-ALL", "HIGH", "web.address",
                "Gatus binds to 0.0.0.0 with metrics enabled and no authentication.",
                "Bind to 127.0.0.1 behind a TLS reverse proxy or enable OIDC/Basic auth.",
            ))

    # 4. Endpoints TLS skip & SSRF metadata targets
    for idx, ep in enumerate(cfg.get("endpoints") if isinstance(cfg.get("endpoints"), list) else []):
        if not isinstance(ep, dict):
            continue
        ep_path = f"endpoints[{idx}]"
        client = ep.get("client") or {}
        if isinstance(client, dict) and client.get("insecure") is True:
            findings.append(Finding(
                "GAT-TLS-INSECURE", "HIGH", f"{ep_path}.client.insecure",
                f"Endpoint '{ep.get('name', idx)}' disables TLS certificate verification (insecure: true).",
                "Set client.insecure: false and trust proper CA certificates.",
            ))
        url = str(ep.get("url", ""))
        if url:
            p = urlparse(url)
            host = (p.hostname or "").lower().strip("[]")
            if host in SSRF_HOSTS:
                findings.append(Finding(
                    "GAT-SSRF-META", "CRITICAL", f"{ep_path}.url",
                    f"Endpoint targets cloud metadata IP/host ({host}), posing an SSRF credential leak risk.",
                    "Remove cloud metadata endpoints from Gatus probes and enforce egress firewall rules.",
                ))

    # 5. Alerting webhook HTTPS
    alerting = cfg.get("alerting") or {}
    if isinstance(alerting, dict):
        for prov, pcfg in alerting.items():
            if not isinstance(pcfg, dict):
                continue
            for key in ("webhook-url", "url", "custom-url"):
                u = str(pcfg.get(key, ""))
                if u:
                    p = urlparse(u)
                    if p.scheme == "http" and not _is_loopback(p.hostname or ""):
                        findings.append(Finding(
                            "GAT-ALERT-HTTP", "HIGH", f"alerting.{prov}.{key}",
                            f"Alerting webhook for '{prov}' uses unencrypted http://.",
                            "Switch alerting webhook URLs to https://.",
                        ))

    # 6. Storage DB password & SSL
    storage = cfg.get("storage") or {}
    if isinstance(storage, dict) and str(storage.get("type", "")).lower() == "postgres":
        dsn = str(storage.get("path", ""))
        p = urlparse(dsn)
        pw = unquote(p.password or "")
        if _is_weak(pw, 16):
            findings.append(Finding(
                "GAT-DB-PASS", "CRITICAL", "storage.path",
                "PostgreSQL storage DSN has missing or weak password (<16 chars).",
                "Use a 16+ char random PostgreSQL password injected via environment variable.",
            ))
        if "sslmode=disable" in dsn.lower():
            findings.append(Finding(
                "GAT-DB-SSL-OFF", "HIGH", "storage.path",
                "PostgreSQL storage DSN explicitly disables SSL (sslmode=disable).",
                "Set sslmode=require or sslmode=verify-full.",
            ))

    return findings


def run_self_test() -> None:
    bad_yaml = """
web:
  address: 0.0.0.0
metrics: true
storage:
  type: postgres
  path: postgres://gatus:weak@pg.corp.example:5432/gatus?sslmode=disable
alerting:
  slack:
    webhook-url: http://hooks.corp.example/services/abc
endpoints:
  - name: meta-probe
    url: http://169.254.169.254/latest/meta-data/
    client:
      insecure: true
"""
    f_bad = audit_config(yaml.safe_load(bad_yaml))
    ids = {f.rule_id for f in f_bad}
    for req in ("GAT-METRICS-OPEN", "GAT-BIND-ALL", "GAT-TLS-INSECURE", "GAT-SSRF-META",
                "GAT-ALERT-HTTP", "GAT-DB-PASS", "GAT-DB-SSL-OFF"):
        assert req in ids, f"Missing {req}; got {ids}"

    good_yaml = """
web:
  address: 127.0.0.1
metrics: true
security:
  basic:
    username: ops_admin
    password-bcrypt-base64: JDJhJDEwJEV4YW1wbGVIaWdoRW50cm9weUhhc2hWYWx1ZTEyMzQ1Njc4OTA=
storage:
  type: sqlite
  path: /data/gatus.db
alerting:
  slack:
    webhook-url: https://hooks.slack.com/services/T00/B00/XXXX
endpoints:
  - name: api-health
    url: https://api.corp.example/health
    client:
      insecure: false
"""
    f_ok = audit_config(yaml.safe_load(good_yaml))
    assert len(f_ok) == 0, f"Expected 0 findings on hardened config, got {f_ok}"
    print(f"GATUS SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_ok)}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Gatus config.yaml security auditor")
    ap.add_argument("config_file", nargs="?", help="Path to Gatus config.yaml")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run self-test")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.config_file:
        ap.error("Provide config_file or --self-test")
    cfg = yaml.safe_load(Path(args.config_file).read_text(encoding="utf-8"))
    findings = audit_config(cfg)
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.path}): {f.message} -> {f.remediation}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
