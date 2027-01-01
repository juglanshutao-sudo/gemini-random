#!/usr/bin/env python3
"""Offline Dagster YAML (dagster.yaml) & .env Pipeline Security Auditor CLI."""
import argparse
import json
import re
import sys
from urllib.parse import parse_qs, urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "postgres", "db", "dagster-db"}
WEAK_SECRETS = {"changeme", "secret", "password", "dagster", "test", "admin", "123456", "default"}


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


def parse_env_and_yaml(text: str):
    """Parse flat YAML key: value pairs (tracking top-level block context) and .env KEY=VALUE lines."""
    kv = {}
    ctx_kv = {}
    current_section = None
    for lineno, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        s = stripped
        if s.startswith("export "):
            s = s[7:].strip()
        m_env = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", s)
        if m_env:
            k, v = m_env.group(1), strip_value(m_env.group(2))
            kv[k] = (v, lineno)
            continue
        m_yaml = re.match(r"^-?\s*([A-Za-z0-9_.-]+)\s*:\s*(.*)$", s)
        if m_yaml:
            k, raw_v = m_yaml.group(1), m_yaml.group(2).strip()
            v = strip_value(raw_v)
            if indent == 0 and not v:
                current_section = k.lower()
            elif indent == 0 and v:
                current_section = None
            kv[k] = (v, lineno)
            if current_section:
                ctx_kv[f"{current_section}.{k.lower()}"] = (v, lineno)
    return kv, ctx_kv


def audit_dagster(text: str):
    findings = []
    kv, ctx_kv = parse_env_and_yaml(text)

    def add(rule_id, severity, line, message, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "line": line,
            "message": message, "remediation": remediation,
        })

    # 1. Hardcoded Postgres password in YAML or env
    for key in ("password", "DAGSTER_PG_PASSWORD", "POSTGRES_PASSWORD"):
        if key in kv:
            val, ln = kv[key]
            if val and not is_env_placeholder(val) and not re.match(r"^env\s*:", val, re.I):
                sev = "CRITICAL" if (val.lower() in WEAK_SECRETS or len(val) < 12) else "HIGH"
                add("DAG-001", sev, ln, f"Hardcoded plaintext database secret in `{key}`.",
                    "Reference secrets via `env: DAGSTER_PG_PASSWORD` in dagster.yaml and inject from a secret manager.")

    # 2. Telemetry enabled in restricted/air-gapped deployment (context-scoped)
    if "telemetry.enabled" in ctx_kv:
        val, ln = ctx_kv["telemetry.enabled"]
        if val.lower() in ("true", "1", "yes"):
            add("DAG-002", "MEDIUM", ln, "Dagster usage telemetry is enabled (`telemetry.enabled: true`).",
                "Set `telemetry: { enabled: false }` to prevent outbound metadata leakage.")

    # 3. Exposed webserver bind address 0.0.0.0 without TLS proxy
    for key in ("DAGSTER_WEBSERVER_HOST", "host"):
        if key in kv:
            val, ln = kv[key]
            if val in ("0.0.0.0", "::", "*", "::ffff:0.0.0.0"):
                add("DAG-003", "HIGH", ln, f"Dagster webserver/service bound to wildcard interface `{val}`.",
                    "Bind to `127.0.0.1` behind an authenticated TLS reverse proxy.")

    # 4. Insecure remote PostgreSQL URL without SSL (query-parsed)
    for key in ("DAGSTER_PG_URL", "DATABASE_URL", "postgres_url"):
        if key in kv:
            val, ln = kv[key]
            if not val or is_env_placeholder(val):
                continue
            try:
                u = urlparse(val)
                host = (u.hostname or "").lower()
                if u.scheme.startswith("postgres") and host and host not in LOCAL_HOSTS:
                    qs = parse_qs(u.query)
                    sslmodes = [m.lower() for m in qs.get("sslmode", [])]
                    if not any(m in ("require", "verify-ca", "verify-full") for m in sslmodes):
                        add("DAG-004", "HIGH", ln, f"Remote PostgreSQL URL `{key}` lacks `sslmode=require/verify-full`.",
                            "Append `?sslmode=verify-full` (or `sslmode=require`) for remote Postgres connections.")
            except ValueError:
                add("DAG-004", "MEDIUM", ln, f"Malformed database URL in `{key}`.", "Validate URI syntax.")

    # 5. Unbounded run concurrency (DoS risk)
    if "max_concurrent_runs" in kv:
        val, ln = kv["max_concurrent_runs"]
        try:
            n = int(val)
            if n <= 0 or n > 100:
                add("DAG-005", "MEDIUM", ln, f"Unsafe `max_concurrent_runs: {n}` (unbounded or excessive).",
                    "Set `max_concurrent_runs` to a bounded positive integer (e.g., 10–50) matching cluster capacity.")
        except ValueError:
            add("DAG-005", "MEDIUM", ln, f"Non-integer `max_concurrent_runs: {val}`.", "Set a valid positive integer.")

    # 6. DockerRunLauncher privileged/root or host network (parsed non-comment lines with exact line numbers)
    if "privileged" in kv:
        val, ln = kv["privileged"]
        if val.lower() in ("true", "1", "yes"):
            add("DAG-006", "CRITICAL", ln, "Containerized run launcher enables `privileged: true`.",
                "Remove `privileged: true` and drop unnecessary Linux capabilities.")
    if "network_mode" in kv:
        val, ln = kv["network_mode"]
        if val.lower() == "host":
            add("DAG-007", "HIGH", ln, "Run launcher uses `network_mode: host`, breaking container network isolation.",
                "Use a dedicated bridge network instead of host networking.")

    # 7. Plaintext HTTP S3/MinIO compute log endpoint
    if "endpoint_url" in kv:
        val, ln = kv["endpoint_url"]
        try:
            u = urlparse(val)
            if u.scheme == "http" and (u.hostname or "").lower() not in LOCAL_HOSTS:
                add("DAG-008", "HIGH", ln, f"Plaintext HTTP remote compute-log storage endpoint `{val}`.",
                    "Use HTTPS for remote S3/GCS/MinIO compute log endpoints.")
        except ValueError:
            add("DAG-008", "MEDIUM", ln, "Malformed `endpoint_url`.", "Provide a valid HTTPS endpoint URL.")

    # 8. Weak/default Dagster Cloud / GraphQL API token
    for key in ("DAGSTER_CLOUD_API_TOKEN", "DAGSTER_GRAPHQL_TOKEN"):
        if key in kv:
            val, ln = kv[key]
            if val and not is_env_placeholder(val) and (val.lower() in WEAK_SECRETS or len(val) < 16):
                add("DAG-009", "CRITICAL", ln, f"Weak or placeholder API token in `{key}`.",
                    "Rotate to a high-entropy token (>= 32 chars) stored in a vault.")

    score = max(0, 100 - sum({"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}.get(f["severity"], 5) for f in findings))
    return {"tool": "dagster-yaml-pipeline-sec-auditor", "score": score, "findings_count": len(findings), "findings": findings}


def _self_test():
    insecure = """
telemetry:
  enabled: true
run_coordinator:
  config:
    max_concurrent_runs: -1
storage:
  postgres:
    password: "changeme" # dev default
endpoint_url: http://s3.prod.example.com:9000
privileged: true
network_mode: "host" # unsafe
DAGSTER_WEBSERVER_HOST=0.0.0.0
DAGSTER_PG_URL=postgresql://dagster:pass@db.prod.example.com:5432/dagster
DAGSTER_CLOUD_API_TOKEN=test
"""
    secure = """
telemetry:
  enabled: false
run_monitoring:
  enabled: true
run_coordinator:
  config:
    max_concurrent_runs: 16
# privileged: true
# network_mode: host
DAGSTER_WEBSERVER_HOST=127.0.0.1
DAGSTER_PG_URL=postgresql://dagster@db.prod.example.com:5432/dagster?sslmode=verify-full
DAGSTER_CLOUD_API_TOKEN=${DAGSTER_CLOUD_TOKEN}
endpoint_url: https://s3.prod.example.com
"""
    r_bad = audit_dagster(insecure)
    r_ok = audit_dagster(secure)
    rule_ids = {f["rule_id"] for f in r_bad["findings"]}
    assert {"DAG-001", "DAG-002", "DAG-003", "DAG-004", "DAG-005", "DAG-006", "DAG-007", "DAG-008", "DAG-009"}.issubset(rule_ids), rule_ids
    dag006 = [f for f in r_bad["findings"] if f["rule_id"] == "DAG-006"][0]
    assert dag006["line"] > 1, dag006
    assert r_ok["findings_count"] == 0 and r_ok["score"] == 100, r_ok
    print(f"DAGSTER AUDITOR SELF-TEST PASS: bad_findings={r_bad['findings_count']} score={r_bad['score']}, secure_findings=0 score=100")


def main():
    ap = argparse.ArgumentParser(description="Offline Dagster YAML/.env Pipeline Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to dagster.yaml or .env file")
    ap.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = ap.parse_args()
    if args.self_test:
        _self_test()
        return
    if not args.file:
        ap.error("Provide a file path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        res = audit_dagster(f.read())
    print(json.dumps(res, indent=2))
    sys.exit(1 if any(x["severity"] in ("CRITICAL", "HIGH") for x in res["findings"]) else 0)


if __name__ == "__main__":
    main()
