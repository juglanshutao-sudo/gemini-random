#!/usr/bin/env python3
"""Keycloak keycloak.conf IAM Security Auditor (V3 hardened)."""
import argparse, json, re, sys

ENV_REF_RE = re.compile(r"^\$\{[A-Za-z0-9_.]+\}$")
WEAK_TLS_RE = re.compile(r"(?:sslv[23]|tlsv1(?:\.0|\.1)?(?![.\d]))", re.I)

def strip_value(raw_v):
    v = raw_v.strip()
    if not v:
        return ""
    if v[0] in ("'", '"'):
        q = v[0]
        end = v.find(q, 1)
        if end != -1:
            return v[1:end]
        return v[1:]
    return re.split(r"\s+#", v, maxsplit=1)[0].strip()

def parse_kv(text):
    cfg = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        cfg[k.strip().lower()] = (strip_value(v), lineno)
    return cfg

def audit_keycloak(text):
    cfg = parse_kv(text)
    findings = []
    def add(rule, sev, lineno, msg):
        findings.append({"rule": rule, "severity": sev, "line": lineno, "message": msg})

    if cfg.get("http-enabled", ("false", 0))[0].lower() == "true":
        add("KC-001", "HIGH", cfg["http-enabled"][1], "Plaintext HTTP listener enabled (http-enabled=true).")
    if cfg.get("hostname-strict", ("true", 0))[0].lower() == "false":
        add("KC-002", "HIGH", cfg["hostname-strict"][1], "hostname-strict=false allows Host header spoofing.")
    if cfg.get("hostname-strict-https", ("true", 0))[0].lower() == "false":
        add("KC-003", "HIGH", cfg["hostname-strict-https"][1], "hostname-strict-https=false permits non-HTTPS canonical URLs.")
    for secret_key in ("db-password", "https-key-store-password", "https-trust-store-password"):
        if secret_key in cfg:
            pw, ln = cfg[secret_key]
            if not pw or not ENV_REF_RE.match(pw):
                add("KC-004", "CRITICAL", ln, f"{secret_key} is empty, fallback-defaulted, or hardcoded plaintext; use strict ${{ENV_VAR}} or ${{vault.key}}.")
    if cfg.get("proxy-headers", ("", 0))[0].lower() in ("xforwarded", "forwarded") and cfg.get("hostname-strict", ("true", 0))[0].lower() == "false":
        add("KC-005", "MEDIUM", cfg["proxy-headers"][1], "proxy-headers enabled while hostname-strict=false increases X-Forwarded-Host risk.")
    if cfg.get("metrics-enabled", ("false", 0))[0].lower() == "true" and "http-management-port" not in cfg:
        add("KC-006", "MEDIUM", cfg["metrics-enabled"][1], "metrics-enabled=true without explicit http-management-port isolation.")
    if "https-protocols" in cfg:
        proto, ln = cfg["https-protocols"]
        if WEAK_TLS_RE.search(proto):
            add("KC-007", "HIGH", ln, f"Deprecated TLS/SSL protocol allowed in https-protocols: {proto}")
    return findings

def self_test():
    insecure = """
    http-enabled=true
    hostname-strict=false
    hostname-strict-https=false
    db-password=${KC_PW:-fallbacksecret}
    proxy-headers=xforwarded
    metrics-enabled=true
    https-protocols=TLSv1.1,TLSv1.2
    """
    hardened = """
    http-enabled=false
    hostname=auth.example.com
    hostname-strict=true
    hostname-strict-https=true
    db-password="${KC_DB_PASSWORD}" # quoted env ref with inline comment
    https-key-store-password=${vault.ks_pass}
    metrics-enabled=true
    http-management-port=9000
    https-protocols=TLSv1.2,TLSv1.3
    """
    f1 = {x["rule"] for x in audit_keycloak(insecure)}
    f2 = audit_keycloak(hardened)
    assert f1 == {"KC-001", "KC-002", "KC-003", "KC-004", "KC-005", "KC-006", "KC-007"}, f"Unexpected: {f1}"
    assert len(f2) == 0, f"Expected 0 findings on hardened config, got {f2}"
    print("Keycloak auditor --self-test: 2/2 PASSED (V3)")

def main():
    ap = argparse.ArgumentParser(description="Keycloak keycloak.conf security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.file:
        ap.error("Provide a keycloak.conf file or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_keycloak(fh.read())
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    sys.exit(1 if res else 0)

if __name__ == "__main__":
    main()
