"""Offline Keycloak keycloak.conf Authentication & Transport Security Auditor CLI."""
import argparse
import json
import re
import sys
from pathlib import Path


def parse_keycloak_conf(text):
    cfg = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.split(r"\s+#", line, 1)[0].strip()
        if "=" in line:
            k, v = line.split("=", 1)
            cfg[k.strip().lower()] = v.strip()
    return cfg


def audit_keycloak_text(text):
    findings = []
    cfg = parse_keycloak_conf(text)

    # KCL001: http-enabled=true without edge proxy
    http_on = cfg.get("http-enabled", "false").lower() == "true"
    proxy = cfg.get("proxy-headers", cfg.get("proxy", "")).lower()
    if http_on and not proxy:
        findings.append({
            "rule": "KCL001",
            "severity": "CRITICAL",
            "message": "http-enabled=true without TLS termination proxy-headers exposes OIDC/OAuth tokens over plaintext HTTP.",
        })

    # KCL002: hostname-strict=false (host header injection)
    if cfg.get("hostname-strict", "true").lower() == "false":
        findings.append({
            "rule": "KCL002",
            "severity": "HIGH",
            "message": "hostname-strict=false allows Host header spoofing in OIDC issuer/redirect URLs.",
        })

    # KCL003: dev database (dev-file / dev-mem)
    db = cfg.get("db", "dev-file").lower()
    if db in ("dev-file", "dev-mem"):
        findings.append({
            "rule": "KCL003",
            "severity": "HIGH",
            "message": f"db={db} is an embedded development database; use postgres/mysql/mariadb in production.",
        })

    # KCL004: missing HTTPS cert/key when not behind proxy
    has_cert = bool(cfg.get("https-certificate-file") and cfg.get("https-certificate-key-file")) or bool(cfg.get("https-key-store-file"))
    if not has_cert and not proxy:
        findings.append({
            "rule": "KCL004",
            "severity": "HIGH",
            "message": "Neither HTTPS certificate/keystore nor reverse-proxy termination is configured.",
        })

    # KCL005: plaintext db-password hardcoded
    if "db-password" in cfg and not cfg["db-password"].startswith("${"):
        findings.append({
            "rule": "KCL005",
            "severity": "HIGH",
            "message": "Plaintext db-password hardcoded in keycloak.conf; inject via environment variable or vault.",
        })

    # KCL006: metrics/health exposed without dedicated management port
    if (cfg.get("metrics-enabled", "false").lower() == "true" or cfg.get("health-enabled", "false").lower() == "true") and "http-management-port" not in cfg:
        findings.append({
            "rule": "KCL006",
            "severity": "LOW",
            "message": "metrics-enabled/health-enabled active without explicit http-management-port isolation.",
        })

    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description="Keycloak keycloak.conf Security Auditor")
    parser.add_argument("file")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    findings = audit_keycloak_text(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']}: {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
