#!/usr/bin/env python3
"""AdGuard Home AdGuardHome.yaml DNS & Admin Security Auditor (Batch 70 P07)."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List
import yaml

WILDCARD_HOSTS = {"0.0.0.0", "::", ""}
ENCRYPTED_PREFIXES = ("https://", "tls://", "quic://", "h3://", "sdns://")


def audit_adguard_yaml(text: str) -> List[Dict[str, str]]:
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise ValueError("AdGuardHome.yaml root must be a YAML mapping")
    findings: List[Dict[str, str]] = []

    def add(rule: str, sev: str, key: str, msg: str, rem: str) -> None:
        findings.append({"rule": rule, "severity": sev, "key": key, "message": msg, "remediation": rem})

    http_cfg = data.get("http") if isinstance(data.get("http"), dict) else {}
    tls_cfg = data.get("tls") if isinstance(data.get("tls"), dict) else {}
    dns_cfg = data.get("dns") if isinstance(data.get("dns"), dict) else {}
    users = data.get("users") if isinstance(data.get("users"), list) else []

    tls_enabled = bool(tls_cfg.get("enabled", False))
    raw_http_addr = http_cfg.get("address") if http_cfg.get("address") is not None else data.get("bind_host")
    http_addr = str(raw_http_addr).strip() if raw_http_addr not in (None, "") else "0.0.0.0:3000"

    # 1. Admin UI bound to wildcard without TLS
    is_wild_http = http_addr.startswith("0.0.0.0") or http_addr.startswith("[::]") or http_addr == "::" or http_addr.startswith(":")
    if is_wild_http and not tls_enabled:
        add("AGH-001", "CRITICAL", "http.address",
            f"Admin UI listens on '{http_addr}' with tls.enabled=false (plaintext credentials).",
            "Bind http.address to 127.0.0.1 or enable TLS with force_https: true.")

    # 2. Users / authentication
    if not users:
        add("AGH-002", "CRITICAL", "users",
            "No admin users configured; management interface may be unauthenticated.",
            "Configure at least one user with a bcrypt password hash.")
    else:
        for idx, u in enumerate(users):
            pw = str(u.get("password", "")) if isinstance(u, dict) else ""
            if not pw or not (pw.startswith("$2a$") or pw.startswith("$2b$") or pw.startswith("$2y$")):
                add("AGH-002", "CRITICAL", f"users[{idx}].password",
                    "Admin user password is empty or not a bcrypt hash.",
                    "Store passwords exclusively as bcrypt ($2a$/$2b$/$2y$) hashes.")

    # 3. TLS downgrade flags
    if tls_enabled:
        if not bool(tls_cfg.get("force_https", False)):
            add("AGH-003", "HIGH", "tls.force_https",
                "tls.enabled is true but tls.force_https is false, allowing HTTP fallback.",
                "Set tls.force_https: true.")
        if bool(tls_cfg.get("allow_unencrypted_doh", False)):
            add("AGH-004", "HIGH", "tls.allow_unencrypted_doh",
                "tls.allow_unencrypted_doh=true accepts plaintext DoH requests.",
                "Set tls.allow_unencrypted_doh: false unless strictly behind trusted TLS proxy.")

    # 4. Open DNS resolver check
    bind_hosts = dns_cfg.get("bind_hosts") if isinstance(dns_cfg.get("bind_hosts"), list) else []
    allowed_clients = dns_cfg.get("allowed_clients") if isinstance(dns_cfg.get("allowed_clients"), list) else []
    ratelimit = dns_cfg.get("ratelimit", 20)
    try:
        rl_num = int(ratelimit)
    except (TypeError, ValueError):
        rl_num = 0
    if any(str(h).strip() in WILDCARD_HOSTS for h in bind_hosts) and not allowed_clients and rl_num <= 0:
        add("AGH-005", "HIGH", "dns.bind_hosts",
            "DNS listens on wildcard host with ratelimit=0 and no allowed_clients (open resolver / DDoS amplification risk).",
            "Set dns.ratelimit >= 20 and/or restrict dns.allowed_clients to trusted CIDRs.")

    # 5. Plaintext upstream DNS
    upstreams = dns_cfg.get("upstream_dns") if isinstance(dns_cfg.get("upstream_dns"), list) else []
    plain_upstreams = []
    for u in upstreams:
        us = str(u).strip()
        if not us or us.startswith("#"):
            continue
        target = us.split("]", 1)[1].strip() if us.startswith("[/") and "]" in us else us
        if target and not target.lower().startswith(ENCRYPTED_PREFIXES):
            plain_upstreams.append(us)
    if plain_upstreams:
        add("AGH-006", "MEDIUM", "dns.upstream_dns",
            f"Unencrypted upstream DNS servers configured: {', '.join(plain_upstreams[:3])}.",
            "Migrate upstreams to DoH (https://), DoT (tls://), or DoQ (quic://).")

    # 6. DNSSEC validation
    if not bool(dns_cfg.get("enable_dnssec", False)):
        add("AGH-007", "LOW", "dns.enable_dnssec",
            "DNSSEC validation (dns.enable_dnssec) is disabled.",
            "Enable dns.enable_dnssec: true to detect forged DNS responses.")

    # 7. Query log auditability
    qlog = data.get("querylog") if isinstance(data.get("querylog"), dict) else {}
    if qlog and not bool(qlog.get("enabled", True)):
        add("AGH-008", "INFO", "querylog.enabled",
            "DNS query logging is disabled, reducing incident response visibility.",
            "Enable querylog.enabled: true with bounded retention interval.")

    return findings


def run_self_test() -> None:
    vuln = """
http:
  address: 0.0.0.0:3000
users: []
tls:
  enabled: false
dns:
  bind_hosts:
    - 0.0.0.0
  ratelimit: 0
  allowed_clients: []
  upstream_dns:
    - 8.8.8.8
    - 1.1.1.1
  enable_dnssec: false
querylog:
  enabled: false
"""
    f1 = audit_adguard_yaml(vuln)
    r1 = {f["rule"] for f in f1}
    assert {"AGH-001", "AGH-002", "AGH-005", "AGH-006", "AGH-007", "AGH-008"}.issubset(r1), r1

    hard = """
http:
  address: 127.0.0.1:3000
users:
  - name: admin
    password: "$2y$10$abcdefghijklmnopqrstuv1234567890123456789012345678901"
tls:
  enabled: true
  force_https: true
  allow_unencrypted_doh: false
dns:
  bind_hosts:
    - 192.168.1.2
  ratelimit: 30
  allowed_clients:
    - 192.168.1.0/24
  upstream_dns:
    - https://dns.quad9.net/dns-query
    - tls://1.1.1.1
  enable_dnssec: true
querylog:
  enabled: true
"""
    f2 = audit_adguard_yaml(hard)
    assert len(f2) == 0, f"Expected 0 findings, got {f2}"
    print(f"SELF-TEST PASS: vulnerable={len(f1)}, hardened=0")


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit AdGuardHome.yaml for DNS and admin security issues.")
    ap.add_argument("yaml_file", nargs="?", help="Path to AdGuardHome.yaml")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    ap.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.yaml_file:
        ap.print_help()
        return 1
    try:
        findings = audit_adguard_yaml(Path(args.yaml_file).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, yaml.YAMLError) as exc:
        print(f"Error auditing {args.yaml_file}: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} ({f['key']}): {f['message']}")
        if not findings:
            print("OK: No AdGuard Home security issues detected.")
    return 2 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
