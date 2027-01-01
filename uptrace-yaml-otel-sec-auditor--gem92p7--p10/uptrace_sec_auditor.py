#!/usr/bin/env python3
"""Offline Uptrace YAML (uptrace.yml) OpenTelemetry APM Security Auditor CLI."""
import argparse
import json
import re
import sys
from urllib.parse import parse_qs, urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "clickhouse", "postgres", "uptrace"}
WEAK_SECRETS = {"secret", "changeme", "uptrace", "password", "test", "default", "project1_secret_token", "123456"}


def strip_value(v: str) -> str:
    """Quote-aware value unquoting and inline comment stripping."""
    v = v.strip()
    if not v:
        return ""
    if v[0] in ('"', "'"):
        q = v[0]
        m = re.match(rf"^{q}((?:\\.|[^{q}])*){q}(?:\s+#.*)?$", v)
        if m:
            return m.group(1)
    return re.split(r"\s+#", v, maxsplit=1)[0].strip()


def is_env_placeholder(v: str) -> bool:
    return bool(re.match(r"^\$\{[A-Za-z_][A-Za-z0-9_:-]*\}$", v))


def parse_yaml_lines(text: str):
    items = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        m = re.match(r"^-?\s*([A-Za-z0-9_.-]+)\s*:\s*(.*)$", s)
        if not m:
            continue
        k, v = m.group(1), strip_value(m.group(2))
        items.append((k, v, lineno))
    return items


def audit_uptrace(text: str):
    items = parse_yaml_lines(text)
    findings = []

    def add(rule_id, severity, line, message, remediation):
        findings.append({"rule_id": rule_id, "severity": severity, "line": line, "message": message, "remediation": remediation})

    seen_secret = False
    for k, v, ln in items:
        kl = k.lower()
        vl = v.lower()

        # 1. Weak secret_key
        if kl == "secret_key":
            seen_secret = True
            if not is_env_placeholder(v) and (vl in WEAK_SECRETS or len(v) < 32):
                add("UPT-001", "CRITICAL", ln, f"Weak or default `secret_key` (len={len(v)}).",
                    "Set `secret_key` to a >= 32-char cryptographically random string.")

        # 2. Default / weak project ingestion token
        if kl == "token":
            if not is_env_placeholder(v) and (vl in WEAK_SECRETS or len(v) < 16):
                add("UPT-002", "HIGH", ln, f"Weak or default OTel ingestion `token` (`{v}`).",
                    "Rotate ingestion tokens to high-entropy >= 24-char values.")

        # 3. Plaintext HTTP site_url
        if kl == "site_url" and v:
            try:
                u = urlparse(v)
                if u.scheme == "http" and (u.hostname or "").lower() not in LOCAL_HOSTS:
                    add("UPT-003", "HIGH", ln, f"Non-local `site_url` uses plaintext HTTP (`{v}`).",
                        "Serve Uptrace UI over HTTPS (`https://...`).")
            except ValueError:
                add("UPT-003", "MEDIUM", ln, "Malformed `site_url`.", "Fix `site_url` syntax.")

        # 4. Wildcard listen address without TLS
        if kl in ("http", "grpc") and (v.startswith("0.0.0.0:") or v.startswith("[::]:") or v.startswith(":")):
            add("UPT-004", "MEDIUM", ln, f"Listener `{k}: {v}` binds all interfaces directly.",
                "Bind to `127.0.0.1` or terminate TLS via a reverse proxy / mTLS gateway.")

        # 5. Remote ClickHouse or Postgres DSN without TLS / password (query-parsed)
        if kl in ("ch_dsn", "pg_dsn", "dsn") and v and not is_env_placeholder(v):
            try:
                u = urlparse(v if "://" in v else "tcp://" + v)
                host = (u.hostname or "").lower()
                scheme = (u.scheme or "").lower()
                if host and host not in LOCAL_HOSTS:
                    qs = parse_qs(u.query)
                    if scheme.startswith("postgres") or kl == "pg_dsn":
                        sslmodes = [m.lower() for m in qs.get("sslmode", [])]
                        if not any(m in ("require", "verify-ca", "verify-full") for m in sslmodes):
                            add("UPT-005", "HIGH", ln, f"Remote PostgreSQL DSN `{k}` lacks TLS (`sslmode=require/verify-full`).",
                                "Enforce TLS in remote PostgreSQL DSNs.")
                    elif scheme in ("clickhouse", "http", "tcp") or kl == "ch_dsn":
                        secure_vals = [m.lower() for m in qs.get("secure", [])]
                        if scheme != "https" and not any(m in ("true", "1", "yes") for m in secure_vals):
                            add("UPT-005", "HIGH", ln, f"Remote ClickHouse DSN `{k}` lacks TLS (`https://` or `secure=true`).",
                                "Use `https://` or append `?secure=true` for remote ClickHouse DSNs.")
                    if not u.password:
                        add("UPT-006", "HIGH", ln, f"Remote database DSN `{k}` has no password configured.",
                            "Configure strong credentials for remote ClickHouse/PostgreSQL.")
            except ValueError:
                add("UPT-005", "MEDIUM", ln, f"Malformed database DSN in `{k}`.", "Validate DSN URI syntax.")

        # 6. Debug mode enabled
        if kl == "debug" and vl in ("true", "1", "yes"):
            add("UPT-007", "MEDIUM", ln, "Production config enables `debug: true`.",
                "Disable `debug: false` to avoid verbose stack traces and sensitive payload logs.")

        # 7. Weak local auth password
        if kl == "password" and not is_env_placeholder(v) and (vl in WEAK_SECRETS or len(v) < 12):
            add("UPT-008", "HIGH", ln, "Weak or default `password` in uptrace.yml.",
                "Use strong passwords (>= 16 chars) or SSO/OIDC authentication.")

    if not seen_secret:
        add("UPT-001", "CRITICAL", 1, "Missing `secret_key` in uptrace.yml.",
            "Define a >= 32-char random `secret_key`.")

    score = max(0, 100 - sum({"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}.get(f["severity"], 5) for f in findings))
    return {"tool": "uptrace-yaml-otel-sec-auditor", "score": score, "findings_count": len(findings), "findings": findings}


def _self_test():
    bad = """
debug: true
secret_key: "secret" # dev
site_url: http://apm.prod.example.com
listen:
  http: [::]:14318
pg_dsn: postgresql://uptrace@pg.prod.example.com:5432/uptrace?sslmode=disable
ch_dsn: clickhouse://ch.prod.example.com:9000/uptrace
projects:
  - id: 1
    token: project1_secret_token
password: "changeme" # default
"""
    good = """
debug: false
secret_key: ${UPTRACE_SECRET_KEY}
site_url: https://apm.prod.example.com
listen:
  http: 127.0.0.1:14318
pg_dsn: postgresql://uptrace:StrongDbPass99@pg.prod.example.com:5432/uptrace?sslmode=verify-full
ch_dsn: clickhouse://uptrace:StrongChPass99@ch.prod.example.com:9440/uptrace?secure=true
projects:
  - id: 1
    token: ${OTEL_INGEST_TOKEN}
"""
    rb = audit_uptrace(bad)
    rg = audit_uptrace(good)
    ids = {f["rule_id"] for f in rb["findings"]}
    assert {"UPT-001", "UPT-002", "UPT-003", "UPT-004", "UPT-005", "UPT-006", "UPT-007", "UPT-008"}.issubset(ids), ids
    assert rg["findings_count"] == 0 and rg["score"] == 100, rg
    print(f"UPTRACE AUDITOR SELF-TEST PASS: bad_findings={rb['findings_count']} score={rb['score']}, secure_findings=0 score=100")


def main():
    ap = argparse.ArgumentParser(description="Offline Uptrace YAML OpenTelemetry Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to uptrace.yml")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        _self_test()
        return
    if not args.file:
        ap.error("Provide a file path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        res = audit_uptrace(f.read())
    print(json.dumps(res, indent=2))
    sys.exit(1 if any(x["severity"] in ("CRITICAL", "HIGH") for x in res["findings"]) else 0)


if __name__ == "__main__":
    main()
