#!/usr/bin/env python3
"""Offline security auditor for CrowdSec config.yaml configuration files."""
import argparse
import json
import sys
import yaml

LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost"}


def _extract_host(addr: str) -> str:
    s = (addr or "").strip()
    if not s:
        return ""
    if s.startswith("["):
        end = s.find("]")
        return s[1:end].strip().lower() if end != -1 else s.lower()
    if s.startswith(":"):
        return "" if s[1:].isdigit() else s.lower()
    if s.count(":") == 1:
        return s.rsplit(":", 1)[0].strip().lower()
    return s.lower()


def audit_crowdsec_text(text: str) -> dict:
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML: {exc}") from exc
    if raw is None:
        cfg = {}
    elif isinstance(raw, dict):
        cfg = raw
    else:
        raise ValueError(f"Expected YAML mapping at root, got {type(raw).__name__}")

    findings = []

    def add(rid, sev, title, detail, fix):
        findings.append({"id": rid, "severity": sev, "title": title, "detail": detail, "remediation": fix})

    common = cfg.get("common") if isinstance(cfg.get("common"), dict) else {}
    api = cfg.get("api") if isinstance(cfg.get("api"), dict) else {}
    server = api.get("server") if isinstance(api.get("server"), dict) else {}
    tls = server.get("tls") if isinstance(server.get("tls"), dict) else {}
    prom = cfg.get("prometheus") if isinstance(cfg.get("prometheus"), dict) else {}
    db = cfg.get("db_config") if isinstance(cfg.get("db_config"), dict) else {}
    cs = cfg.get("crowdsec_service") if isinstance(cfg.get("crowdsec_service"), dict) else {}
    plugin = cfg.get("plugin_config") if isinstance(cfg.get("plugin_config"), dict) else {}

    # CS-001: LAPI listen_uri exposed on non-loopback or wildcard without TLS
    listen = str(server.get("listen_uri", "127.0.0.1:8080"))
    listen_host = _extract_host(listen)
    has_tls = bool(tls.get("cert_file") and tls.get("key_file"))
    if listen_host not in LOOPBACK_HOSTS and not has_tls:
        add("CS-001", "CRITICAL", "LAPI exposed on non-loopback/wildcard interface without TLS",
            f"api.server.listen_uri='{listen}' (host='{listen_host or '*'}') lacks tls.cert_file/key_file.",
            "Bind LAPI to 127.0.0.1:8080 or configure mTLS cert_file + key_file.")

    # CS-002: TLS missing client verification when exposed
    if has_tls and not (tls.get("ca_cert_path") or tls.get("bouncers_allowed_ou") or tls.get("agents_allowed_ou")):
        add("CS-002", "MEDIUM", "LAPI TLS configured without mTLS CA/OU restrictions",
            "TLS is enabled but ca_cert_path/agents_allowed_ou/bouncers_allowed_ou are unset.",
            "Configure ca_cert_path and allowed OU lists for mutual TLS.")

    # CS-003: Prometheus metrics exposed on non-loopback interface
    if prom.get("enabled", False):
        p_addr = str(prom.get("listen_addr", "127.0.0.1"))
        p_host = _extract_host(p_addr)
        if p_host not in LOOPBACK_HOSTS:
            add("CS-003", "HIGH", "Prometheus metrics exposed beyond loopback",
                f"prometheus.listen_addr='{p_addr}' exposes internal IDS telemetry publicly.",
                "Set prometheus.listen_addr to 127.0.0.1 or ::1.")

    # CS-004: Database weak/plaintext credentials or sqlite without WAL
    db_type = str(db.get("type", "sqlite")).lower()
    if db_type in ("mysql", "postgresql", "postgres"):
        pwd = str(db.get("password", ""))
        if len(pwd) < 12 or pwd.lower() in ("password", "crowdsec", "secret", "admin"):
            add("CS-004", "CRITICAL", "Weak CrowdSec database password",
                f"db_config.password for {db_type} is weak or shorter than 12 chars.",
                "Use a >=20-char high-entropy password and inject via secrets management.")
    elif db_type == "sqlite" and not db.get("use_wal", False):
        add("CS-004", "LOW", "SQLite WAL mode disabled",
            "db_config.use_wal is false, increasing lock contention under alert bursts.",
            "Enable db_config.use_wal: true.")

    # CS-005: CrowdSec detection engine disabled
    if cs.get("enable") is False:
        add("CS-005", "HIGH", "CrowdSec detection service disabled",
            "crowdsec_service.enable is explicitly set to false.",
            "Set crowdsec_service.enable: true unless running a dedicated LAPI-only node.")

    # CS-006: Online CAPI / community blocklist disabled
    if server.get("enable", True) and not server.get("online_client"):
        add("CS-006", "MEDIUM", "Central API (CAPI) online_client unconfigured",
            "api.server.online_client is missing; community threat intelligence is inactive.",
            "Configure api.server.online_client.credentials_path.")

    # CS-007: Profiles path missing
    if server.get("enable", True) and not server.get("profiles_path"):
        add("CS-007", "HIGH", "LAPI remediation profiles_path missing",
            "api.server.profiles_path is unset; alerts may not trigger ban decisions.",
            "Set api.server.profiles_path (e.g. /etc/crowdsec/profiles.yaml).")

    # CS-008: Debug/Trace logging in production
    lvl = str(common.get("log_level", "info")).lower()
    if lvl in ("debug", "trace"):
        add("CS-008", "MEDIUM", "Verbose log_level in production",
            f"common.log_level='{lvl}' can leak sensitive request payloads and fill disks.",
            "Set common.log_level to 'info' or 'warning'.")

    # CS-009: Plugin broker running as root
    if str(plugin.get("user", "")).lower() == "root" or str(plugin.get("group", "")).lower() == "root":
        add("CS-009", "HIGH", "Notification plugins configured to run as root",
            f"plugin_config user={plugin.get('user')} group={plugin.get('group')}.",
            "Run notification plugins under an unprivileged account (e.g. nobody/nogroup).")

    # CS-010: Missing trusted_proxies when LAPI is enabled
    if server.get("enable", True) and not server.get("trusted_proxies"):
        add("CS-010", "LOW", "api.server.trusted_proxies not explicitly restricted",
            "No trusted_proxies list defined; X-Forwarded-For spoofing risk if reverse-proxied.",
            "Explicitly set api.server.trusted_proxies to loopback or internal proxy CIDRs.")

    # CS-011: Global simulation mode enabled
    if common.get("force_simulation", False):
        add("CS-011", "HIGH", "Global force_simulation enabled",
            "common.force_simulation=true simulates decisions rather than enforcing bans.",
            "Disable common.force_simulation in production enforcement mode.")

    sev_weight = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(sev_weight[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def self_test():
    insecure = """
common:
  log_level: debug
  force_simulation: true
config_paths: null
crowdsec_service:
  enable: false
plugin_config:
  user: root
  group: root
db_config:
  type: postgresql
  password: crowdsec
prometheus:
  enabled: true
  listen_addr: "[::]"
api:
  server:
    enable: true
    listen_uri: "[::]:8080"
"""
    res_bad = audit_crowdsec_text(insecure)
    ids = {f["id"] for f in res_bad["findings"]}
    for must in ("CS-001", "CS-003", "CS-004", "CS-005", "CS-006", "CS-007", "CS-008", "CS-009", "CS-010", "CS-011"):
        assert must in ids, f"Missing {must}"

    # Verify non-loopback IPv4 without TLS also triggers CS-001
    res_ip = audit_crowdsec_text("api:\n  server:\n    listen_uri: 10.0.0.5:8080\n")
    assert any(f["id"] == "CS-001" for f in res_ip["findings"]), "Failed to flag non-loopback LAPI"

    hardened = """
common:
  log_level: info
  force_simulation: false
crowdsec_service:
  enable: true
plugin_config:
  user: nobody
  group: nogroup
db_config:
  type: sqlite
  use_wal: true
prometheus:
  enabled: true
  listen_addr: 127.0.0.1
api:
  server:
    enable: true
    listen_uri: "[::1]:8080"
    profiles_path: /etc/crowdsec/profiles.yaml
    trusted_proxies:
      - 127.0.0.1
    online_client:
      credentials_path: /etc/crowdsec/online_api_credentials.yaml
    tls:
      cert_file: /etc/crowdsec/ssl/cert.pem
      key_file: /etc/crowdsec/ssl/key.pem
      ca_cert_path: /etc/crowdsec/ssl/ca.pem
"""
    res_ok = audit_crowdsec_text(hardened)
    assert res_ok["total_findings"] == 0 and res_ok["score"] == 100, f"Hardened failed: {res_ok}"
    print(f"CROWDSEC AUDITOR SELF-TEST PASS: insecure_findings={res_bad['total_findings']}, hardened_score={res_ok['score']}")


def main():
    p = argparse.ArgumentParser(description="Offline CrowdSec config.yaml security auditor")
    p.add_argument("config", nargs="?", help="Path to config.yaml")
    p.add_argument("--json", action="store_true")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        p.error("Provide path to config.yaml or use --self-test")
    try:
        with open(args.config, "r", encoding="utf-8") as fh:
            res = audit_crowdsec_text(fh.read())
    except (OSError, ValueError) as exc:
        print(f"Error reading/auditing {args.config}: {exc}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"CrowdSec Security Score: {res['score']}/100 ({res['total_findings']} findings)")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['id']} {f['title']}: {f['detail']} -> {f['remediation']}")


if __name__ == "__main__":
    main()
