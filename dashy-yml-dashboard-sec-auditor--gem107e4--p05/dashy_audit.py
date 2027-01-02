#!/usr/bin/env python3
"""Dashy conf.yml Security Auditor (P05).
Offline static security linter for Dashy self-hosted dashboard YAML configurations.
"""
import argparse, json, re, sys
from typing import Any, Dict, List

try:
    import yaml
except ImportError:
    yaml = None

def _is_truthy(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().lower() in ("true", "yes", "1", "on")
    return False

def parse_yaml(text: str) -> Dict[str, Any]:
    if yaml is None:
        raise RuntimeError("PyYAML is required")
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML syntax: {e}") from e
    return data if isinstance(data, dict) else {}

def audit_dashy(text: str) -> List[Dict[str, str]]:
    try:
        cfg = parse_yaml(text)
    except ValueError as e:
        return [{"rule": "DASHY-PARSE", "severity": "CRITICAL", "message": str(e), "remediation": "Fix YAML syntax errors in conf.yml."}]
    findings: List[Dict[str, str]] = []
    app = cfg.get("appConfig") or {}
    if not isinstance(app, dict):
        app = {}

    # 1. allowConfigEdit enabled
    if _is_truthy(app.get("allowConfigEdit")):
        findings.append({
            "rule": "DASHY-001", "severity": "HIGH",
            "message": "appConfig.allowConfigEdit is enabled, allowing browser users to overwrite conf.yml.",
            "remediation": "Set appConfig.allowConfigEdit: false in production."
        })

    # 2. Authentication presence & strength
    auth = app.get("auth")
    has_auth_provider = False
    if isinstance(auth, dict):
        users_raw = auth.get("users")
        has_users = isinstance(users_raw, list) and len(users_raw) > 0
        has_idp = any(isinstance(auth.get(k), dict) and bool(auth.get(k)) for k in ("oidc", "keycloak", "headerAuth"))
        has_auth_provider = has_users or has_idp
    if not isinstance(auth, dict) or not auth or not has_auth_provider:
        findings.append({
            "rule": "DASHY-002", "severity": "CRITICAL",
            "message": "appConfig.auth is missing or has no active users/IdP configured; dashboard is exposed without authentication.",
            "remediation": "Configure appConfig.auth (users with SHA-256 hash, OIDC, or Keycloak)."
        })
    if isinstance(auth, dict) and auth:
        if _is_truthy(auth.get("enableGuestAccess")):
            findings.append({
                "rule": "DASHY-003", "severity": "HIGH",
                "message": "appConfig.auth.enableGuestAccess is enabled, permitting unauthenticated viewing.",
                "remediation": "Set appConfig.auth.enableGuestAccess: false."
            })
        users = auth.get("users") or []
        if isinstance(users, list):
            for u in users:
                if not isinstance(u, dict):
                    continue
                uname = str(u.get("user", "<unknown>"))
                if "password" in u and u.get("password") is not None:
                    findings.append({
                        "rule": "DASHY-004", "severity": "CRITICAL",
                        "message": f"User '{uname}' uses plaintext 'password' field instead of SHA-256 'hash'.",
                        "remediation": "Replace plaintext password with a 64-char SHA-256 hex digest in 'hash'."
                    })
                h = str(u.get("hash", "")).strip()
                if h and not re.fullmatch(r"[0-9a-fA-F]{64}", h):
                    findings.append({
                        "rule": "DASHY-005", "severity": "HIGH",
                        "message": f"User '{uname}' has malformed/non-SHA256 hash length ({len(h)} chars).",
                        "remediation": "Use a valid 64-character SHA-256 hex digest."
                    })
                weak_hashes = {
                    "8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918",
                    "5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8",
                    "8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92",
                }
                if h.lower() in weak_hashes:
                    findings.append({
                        "rule": "DASHY-006", "severity": "CRITICAL",
                        "message": f"User '{uname}' uses a known default/weak password hash.",
                        "remediation": "Generate a strong unique passphrase (>=16 chars) and re-hash with SHA-256."
                    })
        for idp_key in ("oidc", "keycloak"):
            idp = auth.get(idp_key)
            if isinstance(idp, dict):
                for url_k in ("endpoint", "serverUrl"):
                    v = str(idp.get(url_k, "")).strip()
                    if v.lower().startswith("http://"):
                        findings.append({
                            "rule": "DASHY-007", "severity": "HIGH",
                            "message": f"appConfig.auth.{idp_key}.{url_k} uses plaintext http:// ({v}).",
                            "remediation": "Switch IdP endpoint to https://."
                        })
                if idp.get("clientSecret"):
                    findings.append({
                        "rule": "DASHY-008", "severity": "HIGH",
                        "message": f"appConfig.auth.{idp_key}.clientSecret is hardcoded in conf.yml.",
                        "remediation": "Avoid committing OIDC clientSecret in client-readable conf.yml; use PKCE."
                    })

    # 3. External CSS / Status check HTTP & sensitive header leaks
    ext_css = app.get("externalStyleSheet")
    if isinstance(ext_css, str) and ext_css.strip().lower().startswith("http://"):
        findings.append({
            "rule": "DASHY-009", "severity": "MEDIUM",
            "message": f"externalStyleSheet loads over unencrypted http:// ({ext_css}).",
            "remediation": "Serve external stylesheets over https:// or bundle locally."
        })
    elif isinstance(ext_css, list):
        for item in ext_css:
            if isinstance(item, str) and item.strip().lower().startswith("http://"):
                findings.append({
                    "rule": "DASHY-009", "severity": "MEDIUM",
                    "message": f"externalStyleSheet entry uses unencrypted http:// ({item}).",
                    "remediation": "Serve external stylesheets over https://."
                })

    if _is_truthy(app.get("statusCheckAllowInsecure")):
        findings.append({
            "rule": "DASHY-010", "severity": "MEDIUM",
            "message": "appConfig.statusCheckAllowInsecure is enabled, disabling TLS verification on health checks.",
            "remediation": "Set appConfig.statusCheckAllowInsecure: false and trust your internal CA."
        })

    # 4. Scan sections/items for embedded credentials in URLs or statusCheckHeaders
    sections = cfg.get("sections") or []
    if isinstance(sections, list):
        for sec in sections:
            if not isinstance(sec, dict):
                continue
            for item in (sec.get("items") or []):
                if not isinstance(item, dict):
                    continue
                url = str(item.get("url", ""))
                if re.search(r"(?:https?|ftp|ssh|ws|wss)://[^/\s:@]+:[^/\s@]+@", url, re.IGNORECASE):
                    findings.append({
                        "rule": "DASHY-011", "severity": "HIGH",
                        "message": f"Item '{item.get('title','?')}' embeds credentials in URL.",
                        "remediation": "Remove user:pass@ from dashboard item URLs."
                    })
                hdrs = item.get("statusCheckHeaders") or {}
                if isinstance(hdrs, dict):
                    for hk in hdrs:
                        if str(hk).lower() in ("authorization", "x-api-key", "cookie", "x-auth-token"):
                            findings.append({
                                "rule": "DASHY-012", "severity": "HIGH",
                                "message": f"Item '{item.get('title','?')}' hardcodes sensitive header '{hk}' in statusCheckHeaders.",
                                "remediation": "Remove secrets from client-exposed conf.yml statusCheckHeaders."
                            })

    return findings

def self_test() -> None:
    insecure = """
appConfig:
  allowConfigEdit: "true"
  statusCheckAllowInsecure: true
  externalStyleSheet: HTTP://cdn.example.com/theme.css
  auth:
    enableGuestAccess: true
    users:
      - user: admin
        password: ""
      - user: ops
        hash: 8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918
    oidc:
      endpoint: HTTP://idp.local/realms/main
      clientSecret: hardcoded-secret-123
sections:
  - name: Infra
    items:
      - title: Router
        url: https://admin:pass123@192.168.1.1/
        statusCheckHeaders:
          12345: numeric-key-should-not-crash
          Authorization: Bearer tok_live_123
"""
    hardened = """
appConfig:
  allowConfigEdit: false
  statusCheckAllowInsecure: false
  externalStyleSheet: https://cdn.example.com/theme.css
  auth:
    enableGuestAccess: false
    users:
      - user: admin
        hash: 4a7f9c2e1b8d6f0a3c5e7b9d1f3a5c7e9b1d3f5a7c9e1b3d5f7a9c1e3b5d7f9a
    oidc:
      endpoint: https://idp.example.com/realms/main
sections:
  - name: Infra
    items:
      - title: Router
        url: https://router.internal/
"""
    bad_f = audit_dashy(insecure)
    good_f = audit_dashy(hardened)
    rules = {f["rule"] for f in bad_f}
    expected = {"DASHY-001", "DASHY-003", "DASHY-004", "DASHY-006", "DASHY-007", "DASHY-008", "DASHY-009", "DASHY-010", "DASHY-011", "DASHY-012"}
    assert expected.issubset(rules), f"Missing rules: {expected - rules}"
    assert len(good_f) == 0, f"Hardened config had findings: {good_f}"
    empty_users = audit_dashy("appConfig:\n  auth:\n    users: []\n")
    assert any(f["rule"] == "DASHY-002" for f in empty_users), "Missing DASHY-002 on empty users"
    bad_yaml = audit_dashy("appConfig: [unclosed")
    assert any(f["rule"] == "DASHY-PARSE" for f in bad_yaml), "Missing DASHY-PARSE on invalid YAML"
    print(f"P05 Dashy self-test PASS (insecure={len(bad_f)} findings, hardened=0, empty_users={len(empty_users)})")

def main():
    ap = argparse.ArgumentParser(description="Dashy conf.yml Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to conf.yml")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide a conf.yml path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        findings = audit_dashy(f.read())
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for item in findings:
            print(f"[{item['severity']}] {item['rule']}: {item['message']}")
    sys.exit(1 if findings else 0)

if __name__ == "__main__":
    main()
