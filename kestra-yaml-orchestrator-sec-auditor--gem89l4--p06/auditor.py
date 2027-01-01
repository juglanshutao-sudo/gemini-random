#!/usr/bin/env python3
"""Static security auditor for Kestra application.yml / orchestrator configuration."""
import json
import sys
import yaml

WEAK_PW = {"admin", "kestra", "password", "123456", "changeme", "root", "secret"}

def _get(d, path, default=None):
    if isinstance(d, dict) and path in d:
        return d[path]
    cur = d
    parts = path.split(".")
    for i, part in enumerate(parts):
        if isinstance(cur, dict):
            rem = ".".join(parts[i:])
            if rem in cur:
                return cur[rem]
            if part in cur:
                cur = cur[part]
                continue
        return default
    return cur

def audit_kestra_yaml(text):
    try:
        data = yaml.safe_load(text) or {}
    except yaml.YAMLError as e:
        return {"score": 0, "findings": [{"id": "KES-000", "severity": "HIGH", "message": f"Invalid YAML syntax: {e}", "remediation": "Fix YAML syntax errors before deployment."}]}
    if not isinstance(data, dict):
        return {"score": 0, "findings": [{"id": "KES-000", "severity": "HIGH", "message": "Root YAML must be a mapping.", "remediation": "Provide a valid Kestra YAML mapping."}]}
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    ba_enabled = _get(data, "kestra.server.basic-auth.enabled")
    oidc_auth = _get(data, "micronaut.security.authentication")
    has_sso = isinstance(oidc_auth, str) and oidc_auth.lower() in ("idtoken", "cookie", "bearer", "session", "oauth2")
    if (ba_enabled is False or ba_enabled is None) and not has_sso:
        add("KES-001", "CRITICAL", "Kestra basic-auth is disabled or omitted without OIDC/SSO, exposing workflow execution APIs.", "Set kestra.server.basic-auth.enabled: true or configure micronaut.security.authentication OIDC/SSO.")

    ba_pw = str(_get(data, "kestra.server.basic-auth.password", "") or "")
    if ba_pw and (ba_pw.lower() in WEAK_PW or (not ba_pw.startswith("${") and len(ba_pw) < 12)):
        add("KES-002", "CRITICAL", f"Weak kestra.server.basic-auth.password (len={len(ba_pw)}).", "Use a >=16-char secret referenced via environment variable ${KESTRA_ADMIN_PASSWORD}.")

    cors = _get(data, "micronaut.server.cors.configurations.web.allowed-origins") or _get(data, "kestra.security.cors.allowed-origins")
    if cors == "*" or (isinstance(cors, list) and "*" in cors):
        add("KES-003", "HIGH", "Wildcard CORS allowed-origins ('*') permits cross-origin API abuse.", "Restrict allowed-origins to explicit trusted UI origins.")

    datasources = _get(data, "datasources") or {}
    if isinstance(datasources, dict):
        tls_flagged = False
        pw_flagged = False
        for ds_name, ds in datasources.items():
            if not isinstance(ds, dict):
                continue
            url = str(ds.get("url", ""))
            pw = str(ds.get("password", ""))
            if not tls_flagged and ("sslmode=disable" in url.lower() or "usessl=false" in url.lower()):
                add("KES-004", "HIGH", f"Datasource '{ds_name}' JDBC URL explicitly disables TLS (sslmode=disable/useSSL=false).", "Enable TLS (sslmode=verify-full or useSSL=true).")
                tls_flagged = True
            if not pw_flagged and pw and (pw.lower() in WEAK_PW or (not pw.startswith("${") and len(pw) < 12)):
                add("KES-005", "HIGH", f"Hardcoded or weak datasource password in YAML ({ds_name}).", "Inject datasource credentials via secrets/env substitution.")
                pw_flagged = True

    docker_cfg = _get(data, "kestra.tasks.scripts.docker") or {}
    if isinstance(docker_cfg, dict):
        if docker_cfg.get("privileged") is True:
            add("KES-006", "CRITICAL", "Script runner Docker containers configured with privileged: true (container escape risk).", "Set privileged: false and drop unnecessary Linux capabilities.")
        if str(docker_cfg.get("network-mode", "")).lower() == "host":
            add("KES-007", "HIGH", "Script runner uses network-mode: host, exposing host/metadata services.", "Use an isolated bridge network for script tasks.")

    if _get(data, "endpoints.all.sensitive") is False:
        add("KES-008", "MEDIUM", "Micronaut management endpoints marked sensitive: false.", "Keep endpoints.all.sensitive: true and restrict actuator ports internally.")

    score = max(0, 100 - sum({"CRITICAL": 25, "HIGH": 15, "MEDIUM": 10, "LOW": 5}[f["severity"]] for f in findings))
    return {"score": score, "findings": findings}

def run_tests():
    bad = """
kestra:
  server:
    basic-auth:
      enabled: false
      username: admin
      password: kestra
  tasks:
    scripts:
      docker:
        privileged: true
        network-mode: host
micronaut:
  server:
    cors:
      configurations:
        web:
          allowed-origins:
            - "*"
datasources:
  postgres:
    url: jdbc:postgresql://db:5432/kestra?sslmode=disable
    password: admin
endpoints:
  all:
    sensitive: false
"""
    r_bad = audit_kestra_yaml(bad)
    ids = {f["id"] for f in r_bad["findings"]}
    assert ids == {"KES-001","KES-002","KES-003","KES-004","KES-005","KES-006","KES-007","KES-008"}, f"Got {ids}"

    # Test malformed YAML -> KES-000
    r_mal = audit_kestra_yaml("kestra: [unclosed")
    assert r_mal["findings"][0]["id"] == "KES-000"

    # Test dotted keys + OIDC SSO suppression
    sso_flat = """
micronaut.security.authentication: idtoken
datasources:
  default:
    url: jdbc:postgresql://db.internal:5432/kestra?sslmode=verify-full
    password: "${KESTRA_DB_PASSWORD}"
"""
    r_sso = audit_kestra_yaml(sso_flat)
    assert r_sso["findings"] == [] and r_sso["score"] == 100

    good = """
kestra:
  server:
    basic-auth:
      enabled: true
      username: ops_admin
      password: "${KESTRA_BASIC_AUTH_PASS}"
  tasks:
    scripts:
      docker:
        privileged: false
        network-mode: kestra_isolated
micronaut:
  server:
    cors:
      configurations:
        web:
          allowed-origins:
            - "https://kestra.internal.example.com"
datasources:
  postgres:
    url: jdbc:postgresql://db.internal:5432/kestra?sslmode=verify-full
    password: "${KESTRA_DB_PASSWORD}"
endpoints:
  all:
    sensitive: true
"""
    r_good = audit_kestra_yaml(good)
    assert r_good["findings"] == [] and r_good["score"] == 100
    print(f"PASS Kestra auditor: bad_findings={len(r_bad['findings'])}, sso_score={r_sso['score']}, good_score={r_good['score']}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] != "--test":
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            print(json.dumps(audit_kestra_yaml(f.read()), indent=2))
    else:
        run_tests()
