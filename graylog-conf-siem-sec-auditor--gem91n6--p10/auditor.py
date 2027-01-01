#!/usr/bin/env python3
"""Graylog server.conf Offline Security Configuration Auditor (Zero-Dependency CLI)."""
import argparse, json, re
from urllib.parse import urlparse

LOOPBACK = {"127.0.0.1", "localhost", "::1"}

def parse_graylog_conf(text: str):
    cfg = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] in ('"', "'"):
                q = v[0]
                end = v.find(q, 1)
                v = v[1:end] if end != -1 else v[1:]
            else:
                v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
            cfg[k.strip()] = v
    return cfg

def audit_graylog(text: str):
    c = parse_graylog_conf(text)
    findings = []
    def add(rid, sev, key, msg, fix):
        findings.append({"id": rid, "severity": sev, "key": key, "message": msg, "remediation": fix})

    secret = c.get("password_secret", "")
    if len(secret) < 64:
        add("GL-001", "CRITICAL", "password_secret", f"password_secret is missing or shorter than 64 chars (len={len(secret)}).",
            "Generate >=64-char random secret via `pwgen -N 1 -s 96`.")

    root_sha = c.get("root_password_sha2", "")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", root_sha):
        add("GL-002", "CRITICAL", "root_password_sha2", "root_password_sha2 is missing or not a valid 64-hex SHA-256 hash.",
            "Set root_password_sha2 to SHA-256 hash of a strong admin password.")

    bind = c.get("http_bind_address", "127.0.0.1:9000")
    b_clean = bind.strip()
    if b_clean.startswith("["):
        host_part = b_clean[1:b_clean.find("]")].lower() if "]" in b_clean else b_clean.strip("[]").lower()
    elif b_clean.count(":") == 1:
        host_part = b_clean.split(":", 1)[0].lower()
    else:
        host_part = b_clean.lower()
    tls_on = c.get("http_enable_tls", "false").lower() == "true"
    if host_part not in LOOPBACK and not tls_on:
        add("GL-003", "CRITICAL", "http_bind_address/http_enable_tls",
            f"Graylog HTTP API binds to non-loopback ({bind}) without TLS enabled.",
            "Set http_enable_tls = true with valid cert/key, or bind to 127.0.0.1:9000 behind TLS proxy.")

    if tls_on and (not c.get("http_tls_cert_file") or not c.get("http_tls_key_file")):
        add("GL-004", "HIGH", "http_tls_cert_file/key", "TLS enabled but cert or key file path is missing.",
            "Configure both http_tls_cert_file and http_tls_key_file.")

    if c.get("http_enable_cors", "true").lower() == "true":
        add("GL-005", "MEDIUM", "http_enable_cors", "Permissive CORS is enabled on the Graylog REST API.",
            "Set http_enable_cors = false unless explicitly required by a separate frontend origin.")

    if c.get("allow_leading_wildcard_searches", "false").lower() == "true":
        add("GL-006", "MEDIUM", "allow_leading_wildcard_searches", "Leading wildcard searches enabled (DoS / OOM risk on OpenSearch).",
            "Set allow_leading_wildcard_searches = false.")

    tp = c.get("trusted_proxies", "")
    if "0.0.0.0/0" in tp or "::/0" in tp:
        add("GL-007", "HIGH", "trusted_proxies", f"Overly broad trusted_proxies ({tp}) allows X-Forwarded-For spoofing.",
            "Restrict trusted_proxies to exact reverse proxy IPs/CIDRs (e.g., 127.0.0.1/32).")

    hosts_str = c.get("elasticsearch_hosts") or c.get("opensearch_hosts") or ""
    if hosts_str:
        for item in [x.strip() for x in hosts_str.split(",") if x.strip()]:
            u = urlparse(item)
            if u.scheme == "http" and (u.hostname or "") not in LOOPBACK:
                add("GL-008", "HIGH", "elasticsearch_hosts",
                    f"Remote Elasticsearch/OpenSearch node ({u.hostname}) uses plaintext HTTP.",
                    "Use https:// endpoints with TLS verification for all remote search backend nodes.")
                break

    if c.get("root_username", "admin") == "admin" and host_part not in LOOPBACK:
        add("GL-009", "LOW", "root_username", "Default root_username 'admin' exposed on non-loopback bind.",
            "Rename root_username to a non-default administrative identifier.")

    sev_w = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(sev_w.get(f["severity"], 5) for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings}

VULN_CONF = """
password_secret = too_short_secret
root_password_sha2 = notahash
http_bind_address = 0.0.0.0:9000
http_enable_tls = false
http_enable_cors = true
allow_leading_wildcard_searches = true
trusted_proxies = 0.0.0.0/0
elasticsearch_hosts = http://10.0.0.50:9200
root_username = admin
"""

HARDENED_CONF = """
password_secret = a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6a1b2c3d4e5f6g7h8
root_password_sha2 = 8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918
http_bind_address = 127.0.0.1:9000
http_enable_tls = true
http_tls_cert_file = /etc/graylog/tls/server.crt
http_tls_key_file = /etc/graylog/tls/server.key
http_enable_cors = false
allow_leading_wildcard_searches = false
trusted_proxies = 127.0.0.1/32
elasticsearch_hosts = https://10.0.0.50:9200
root_username = siem_root_ops
"""

def self_test():
    rv = audit_graylog(VULN_CONF)
    ids = {f["id"] for f in rv["findings"]}
    expected = {"GL-001","GL-002","GL-003","GL-005","GL-006","GL-007","GL-008","GL-009"}
    assert expected == ids, f"Diff: {expected ^ ids}"
    rh = audit_graylog(HARDENED_CONF)
    assert rh["findings_count"] == 0 and rh["score"] == 100, f"Unexpected hardened findings: {rh}"
    print(f"P10 Graylog SELF-TEST PASS: vuln_findings={rv['findings_count']} (score={rv['score']}), hardened_score={rh['score']}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Graylog server.conf Security Auditor")
    ap.add_argument("--file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        self_test()
    else:
        res = audit_graylog(open(args.file, encoding="utf-8").read())
        print(json.dumps(res, indent=2, ensure_ascii=False) if args.json else f"Score: {res['score']}/100 ({res['findings_count']} findings)")
