#!/usr/bin/env python3
"""Pangolin Tunnel Gateway config.yml Offline Security Auditor (10 Deterministic Rules)."""
import argparse, json
import yaml

def get_path(d, path, default=None):
    cur = d
    for k in path:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur

def audit_pangolin(cfg):
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # PG-01: Default, short, or low-entropy server secret
    secret = str(get_path(cfg, ["server", "secret"], ""))
    if len(secret) < 32 or len(set(secret)) < 8 or secret.lower() in ("changeme", "secret", "pangolin", "default-secret"):
        add("PG-01", "CRITICAL", "server.secret is missing, default, low-entropy, or shorter than 32 chars.", "Generate a 32+ byte CSPRNG hex/base64 secret.")

    # PG-02: Dashboard URL over plaintext HTTP
    dash = str(get_path(cfg, ["app", "dashboard_url"], ""))
    if dash.startswith("http://"):
        add("PG-02", "HIGH", "app.dashboard_url uses plaintext HTTP.", "Serve dashboard strictly over HTTPS.")

    # PG-03: Open signup enabled
    if get_path(cfg, ["flags", "disable_signup_without_invite"], True) is False:
        add("PG-03", "HIGH", "Uninvited public signup is enabled (disable_signup_without_invite=false).", "Set flags.disable_signup_without_invite=true.")

    # PG-04: User org creation allowed unrestricted
    if get_path(cfg, ["flags", "disable_user_create_org"], True) is False:
        add("PG-04", "MEDIUM", "Arbitrary users can create organizations.", "Set flags.disable_user_create_org=true for private gateways.")

    # PG-05: Weak/missing Gerbil WireGuard endpoint or loopback/wildcard
    gerbil_ep = str(get_path(cfg, ["gerbil", "base_endpoint"], "")).strip().lower()
    if not gerbil_ep or gerbil_ep in ("0.0.0.0", "localhost", "127.0.0.1", "::", "::1"):
        add("PG-05", "MEDIUM", "gerbil.base_endpoint is unset or loopback/wildcard.", "Set explicit public domain/IP for WireGuard tunnel endpoint.")

    # PG-06: Admin setup token left enabled
    if get_path(cfg, ["server", "setup_token"], None):
        add("PG-06", "HIGH", "Static server.setup_token remains present in config.", "Remove setup_token after initial bootstrap.")

    # PG-07: SMTP without explicit TLS
    smtp = get_path(cfg, ["email"], {}) or {}
    if smtp.get("smtp_host") and smtp.get("smtp_secure") is not True:
        add("PG-07", "MEDIUM", "SMTP relay configured without smtp_secure=true.", "Enable STARTTLS/TLS (smtp_secure=true).")

    # PG-08: Raw IP / wildcard trust_proxy
    trusted = get_path(cfg, ["server", "trusted_proxies"], []) or []
    if get_path(cfg, ["server", "trust_proxy"], False) is True and (
        not trusted or any(str(p).strip() in ("0.0.0.0/0", "::/0", "*") for p in trusted)
    ):
        add("PG-08", "HIGH", "trust_proxy=true with empty or wildcard trusted_proxies CIDR list.", "Restrict trusted_proxies to explicit reverse-proxy IPs to prevent X-Forwarded-For spoofing.")

    # PG-09: CrowdSec / rate limiting disabled
    if get_path(cfg, ["flags", "enable_rate_limit"], True) is False:
        add("PG-09", "MEDIUM", "Gateway rate limiting is explicitly disabled.", "Keep enable_rate_limit=true.")

    # PG-10: Telemetry or debug logging enabled
    if str(get_path(cfg, ["app", "log_level"], "")).lower() in ("debug", "trace"):
        add("PG-10", "LOW", "Verbose debug/trace logging enabled in production config.", "Use log_level=info or warn.")

    score = max(0, 100 - sum({"CRITICAL":25, "HIGH":15, "MEDIUM":8, "LOW":4}[f["severity"]] for f in findings))
    return {"score": score, "count": len(findings), "findings": findings}

def self_test():
    bad = {
        "app": {"dashboard_url": "http://pangolin.example.com", "log_level": "debug"},
        "server": {"secret": "a" * 40, "setup_token": "init-123", "trust_proxy": True, "trusted_proxies": ["0.0.0.0/0"]},
        "gerbil": {"base_endpoint": "127.0.0.1"},
        "flags": {"disable_signup_without_invite": False, "disable_user_create_org": False, "enable_rate_limit": False},
        "email": {"smtp_host": "mail.example.com"}
    }
    r_bad = audit_pangolin(bad)
    assert r_bad["count"] == 10 and r_bad["score"] == 0, f"Expected 10 findings, got {r_bad}"
    good = {
        "app": {"dashboard_url": "https://pangolin.example.com", "log_level": "info"},
        "server": {"secret": "a9f8e7d6c5b4a39281706f5e4d3c2b1a9f8e7d6c5b4a3928", "trust_proxy": True, "trusted_proxies": ["10.0.0.2/32"]},
        "gerbil": {"base_endpoint": "wg.example.com"},
        "flags": {"disable_signup_without_invite": True, "disable_user_create_org": True, "enable_rate_limit": True},
        "email": {"smtp_host": "mail.example.com", "smtp_secure": True}
    }
    r_good = audit_pangolin(good)
    assert r_good["count"] == 0 and r_good["score"] == 100, f"Expected 0 findings, got {r_good}"
    print(f"P06 PANGOLIN SELF-TEST PASS (insecure={r_bad['count']}/score={r_bad['score']}, secure={r_good['count']}/score={r_good['score']})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Pangolin Tunnel Gateway config.yml Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        self_test()
    else:
        with open(args.file, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
        print(json.dumps(audit_pangolin(data), indent=2, ensure_ascii=False))
