#!/usr/bin/env python3
"""Zoraxy Reverse Proxy config.json Offline Security Auditor (10 Deterministic Rules)."""
import argparse, json

def audit_zoraxy(cfg):
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # ZX-01: Management UI exposed on wildcard without TLS
    listen = str(cfg.get("ListenAddr", "")).strip()
    is_wildcard = listen.startswith("0.0.0.0") or listen.startswith("[::]:") or listen.startswith(":") or listen == "::"
    if is_wildcard and not cfg.get("EnableTLS", False):
        add("ZX-01", "CRITICAL", f"Management portal bound to wildcard ({listen}) with EnableTLS=false.", "Bind ListenAddr to 127.0.0.1 or enable TLS.")

    # ZX-02: Default or weak admin password / NoAuth
    if cfg.get("NoAuth", False):
        add("ZX-02", "CRITICAL", "NoAuth=true disables management portal authentication.", "Set NoAuth=false and enforce strong credentials + 2FA.")

    # ZX-03: TLS SkipVerify enabled globally
    if cfg.get("SkipCertVerify", False):
        add("ZX-03", "HIGH", "SkipCertVerify=true disables upstream TLS certificate verification.", "Disable SkipCertVerify and pin internal CA certificates.")

    # ZX-04: Weak minimum TLS version (case-insensitive)
    min_tls = str(cfg.get("MinTLSVersion", "1.2")).strip()
    if min_tls.upper() in ("1.0", "1.1", "TLS1.0", "TLS1.1", "TLS10", "TLS11"):
        add("ZX-04", "HIGH", f"Deprecated MinTLSVersion={min_tls} permitted.", "Set MinTLSVersion to 1.2 or 1.3.")

    # ZX-05: HSTS disabled
    if not cfg.get("EnableHSTS", False):
        add("ZX-05", "MEDIUM", "HSTS header is disabled.", "Enable EnableHSTS=true for HTTPS virtual hosts.")

    # ZX-06: WebSSH / Remote Terminal exposed
    if cfg.get("EnableWebSSH", False):
        add("ZX-06", "HIGH", "EnableWebSSH=true exposes browser SSH gateway.", "Disable WebSSH unless strictly isolated behind VPN + MFA.")

    # ZX-07: Blacklist/Access control disabled
    if not cfg.get("EnableAccessControl", False):
        add("ZX-07", "MEDIUM", "IP Access Control / Blacklist is disabled.", "Enable EnableAccessControl=true to block abusive scanners.")

    # ZX-08: Proxy rule forwarding to plaintext HTTP without explicit RequireTLS=true or with SkipVerify
    rules = cfg.get("ProxyRules") or []
    if any(r.get("SkipVerify") or (str(r.get("Target", "")).startswith("http://") and r.get("RequireTLS") is not True) for r in rules):
        add("ZX-08", "HIGH", "One or more ProxyRules allow insecure unencrypted/unverified forwarding.", "Enforce RequireTLS=true and disable per-rule SkipVerify.")

    # ZX-09: Auto-ACME disabled while TLS enabled without CertFile and KeyFile
    if cfg.get("EnableTLS", False) and not cfg.get("AutoACME", False) and (not cfg.get("CertFile") or not cfg.get("KeyFile")):
        add("ZX-09", "MEDIUM", "TLS enabled without AutoACME or explicit CertFile+KeyFile pair.", "Configure AutoACME=true or provide both CertFile and KeyFile.")

    # ZX-10: Debug mode enabled
    if cfg.get("DebugMode", False):
        add("ZX-10", "LOW", "DebugMode=true may expose stack traces and headers.", "Set DebugMode=false in production.")

    score = max(0, 100 - sum({"CRITICAL":25, "HIGH":15, "MEDIUM":8, "LOW":4}[f["severity"]] for f in findings))
    return {"score": score, "count": len(findings), "findings": findings}

def self_test():
    bad = {
        "ListenAddr": ":8000", "EnableTLS": False, "NoAuth": True, "SkipCertVerify": True,
        "MinTLSVersion": "tls1.1", "EnableHSTS": False, "EnableWebSSH": True, "EnableAccessControl": False,
        "ProxyRules": [{"Domain": "app.example.com", "Target": "http://10.0.0.5:8080"}],
        "DebugMode": True
    }
    r_bad = audit_zoraxy(bad)
    assert r_bad["count"] == 9 and r_bad["score"] == 0, f"Expected 9 findings, got {r_bad}"
    bad_tls_only = {"ListenAddr": "127.0.0.1:8000", "EnableTLS": True, "AutoACME": False, "CertFile": "/etc/ssl/cert.pem", "EnableHSTS": True, "EnableAccessControl": True, "MinTLSVersion": "1.3"}
    assert any(f["id"] == "ZX-09" for f in audit_zoraxy(bad_tls_only)["findings"])
    good = {
        "ListenAddr": "127.0.0.1:8000", "EnableTLS": True, "AutoACME": True, "NoAuth": False,
        "SkipCertVerify": False, "MinTLSVersion": "1.3", "EnableHSTS": True, "EnableWebSSH": False,
        "EnableAccessControl": True, "ProxyRules": [{"Domain": "app.example.com", "Target": "https://10.0.0.5:8443", "RequireTLS": True, "SkipVerify": False}],
        "DebugMode": False
    }
    r_good = audit_zoraxy(good)
    assert r_good["count"] == 0 and r_good["score"] == 100
    print(f"P07 ZORAXY SELF-TEST PASS (insecure={r_bad['count']}/score={r_bad['score']}, secure={r_good['count']}/score={r_good['score']})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Zoraxy config.json Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        self_test()
    else:
        with open(args.file, "r", encoding="utf-8") as fh:
            print(json.dumps(audit_zoraxy(json.load(fh)), indent=2, ensure_ascii=False))
