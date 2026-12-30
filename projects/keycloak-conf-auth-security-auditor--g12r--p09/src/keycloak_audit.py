"""Keycloak keycloak.conf Authentication, TLS & Proxy Security Auditor (V2 hardened)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def _strip_hash_comment(line: str) -> str:
    out = []
    in_q: str | None = None
    for i, ch in enumerate(line):
        if in_q:
            out.append(ch)
            if ch == in_q and (i == 0 or line[i - 1] != "\\"):
                in_q = None
        else:
            if ch in ('"', "'"):
                in_q = ch
                out.append(ch)
            elif ch == "#":
                break
            else:
                out.append(ch)
    return "".join(out).strip()


def parse_keycloak_conf(text: str) -> dict[str, str]:
    cfg: dict[str, str] = {}
    for raw in text.splitlines():
        line = _strip_hash_comment(raw)
        if not line or "=" not in line:
            continue
        k, v = line.split("=", 1)
        cfg[k.strip()] = v.strip().strip('"').strip("'")
    return cfg


def audit_keycloak_conf(text: str) -> list[dict]:
    cfg = parse_keycloak_conf(text)
    findings: list[dict] = []

    def add(rule: str, sev: str, msg: str, key: str = "") -> None:
        findings.append({"rule": rule, "severity": sev, "key": key, "message": msg})

    http_enabled = cfg.get("http-enabled", "false").lower() == "true"
    proxy_headers = cfg.get("proxy-headers", "").lower()
    legacy_proxy = cfg.get("proxy", "").lower()
    has_cert = bool(cfg.get("https-certificate-file")) and bool(cfg.get("https-certificate-key-file"))

    # KCL007: Deprecated legacy proxy option (removed in Keycloak 25+)
    if legacy_proxy in ("edge", "reencrypt", "passthrough"):
        add("KCL007", "HIGH", f"Legacy proxy={legacy_proxy} is deprecated/removed in Keycloak 25+; migrate to proxy-headers", "proxy")

    valid_proxy_tls = proxy_headers in ("xforwarded", "forwarded")

    # KCL001: Plaintext HTTP without modern proxy-headers TLS termination
    if http_enabled and not valid_proxy_tls:
        add("KCL001", "CRITICAL", "http-enabled=true without proxy-headers=xforwarded|forwarded exposes plaintext HTTP", "http-enabled")

    # KCL002: hostname-strict
    if cfg.get("hostname-strict", "true").lower() == "false":
        add("KCL002", "HIGH", "hostname-strict=false enables Host-header injection & redirect tampering", "hostname-strict")
    if valid_proxy_tls and not (cfg.get("hostname") or cfg.get("hostname-url")):
        add("KCL002", "HIGH", "proxy-headers enabled without explicit hostname / hostname-url", "hostname")

    # KCL003: Embedded H2 / dev database
    db = cfg.get("db", "dev-file").lower()
    db_url = cfg.get("db-url", "").lower()
    if db in ("dev-file", "dev-mem", "h2") or db_url.startswith("jdbc:h2:"):
        add("KCL003", "HIGH", f"Embedded/dev H2 database configured (db={db}); use external PostgreSQL/MySQL", "db")

    # KCL004: Missing TLS cert/key when not terminating at reverse proxy
    if not has_cert and not valid_proxy_tls:
        add("KCL004", "CRITICAL", "No https-certificate-file/key-file and no valid proxy-headers TLS termination", "https-certificate-file")

    # KCL005: Hardcoded plaintext db-password (ignore empty or ${...} expressions)
    db_pw = cfg.get("db-password", "")
    if db_pw and not re.match(r"^\$\{.*\}$", db_pw):
        add("KCL005", "HIGH", "Plaintext db-password hardcoded in keycloak.conf; use ${KC_DB_PASSWORD} or vault", "db-password")

    # KCL006: Weak TLS protocols in https-protocols
    protos = [p.strip().lower() for p in cfg.get("https-protocols", "").split(",") if p.strip()]
    weak = [p for p in protos if p in ("tlsv1", "tlsv1.0", "tlsv1.1", "sslv3")]
    if weak:
        add("KCL006", "HIGH", f"Weak TLS protocols enabled in https-protocols: {', '.join(weak)}", "https-protocols")

    # KCL008: Management / admin HTTP exposure
    if cfg.get("http-management-scheme", "").lower() == "http":
        add("KCL008", "HIGH", "http-management-scheme=http exposes management/health endpoints over plaintext", "http-management-scheme")

    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit Keycloak keycloak.conf.")
    ap.add_argument("file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    findings = audit_keycloak_conf(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} ({f['key']}): {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
