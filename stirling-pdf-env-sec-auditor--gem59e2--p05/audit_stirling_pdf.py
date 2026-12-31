#!/usr/bin/env python3
"""Stirling-PDF Self-Hosted .env Security Configuration Auditor."""
from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import urlparse

SEV_WEIGHT = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
WEAK_SECRETS = {
    "", "stirling", "admin", "password", "changeme", "secret", "123456",
    "change-me", "your_secret_here", "stirlingpdf", "root", "test", "example",
}

def parse_dotenv(text: str) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key:
            continue
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            q = val[0]
            inner = val[1:-1]
            if q == '"':
                inner = inner.replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")
            val = inner
        else:
            # Strip unquoted inline comments
            in_q = None
            out = []
            for i, ch in enumerate(val):
                if ch in ("'", '"') and (i == 0 or val[i - 1] != "\\"):
                    in_q = None if in_q == ch else (ch if in_q is None else in_q)
                if ch == "#" and in_q is None and (i == 0 or val[i - 1].isspace()):
                    break
                out.append(ch)
            val = "".join(out).strip()
        env[key.upper()] = val
    return env

def as_bool(val: str | None, default: bool = False) -> bool:
    if val is None or val == "":
        return default
    v = val.strip().lower()
    if v in ("1", "true", "yes", "on"):
        return True
    if v in ("0", "false", "no", "off"):
        return False
    return default

def is_local_host(host: str | None) -> bool:
    if not host:
        return True
    h = host.strip().lower().strip("[]")
    return h in ("localhost", "127.0.0.1", "::1", "stirling-pdf", "db", "postgres")

def audit_env(env: Dict[str, str]) -> Dict[str, object]:
    findings: List[Dict[str, str]] = []
    def add(rule: str, sev: str, key: str, msg: str, fix: str) -> None:
        findings.append({"rule": rule, "severity": sev, "key": key, "message": msg, "remediation": fix})

    # 1. Authentication / Security enabled
    docker_sec = env.get("DOCKER_ENABLE_SECURITY")
    login_sec = env.get("SECURITY_ENABLELOGIN")
    sec_on = as_bool(docker_sec, False) and (login_sec is None or as_bool(login_sec, False))
    if not sec_on:
        add("SPDF-001", "CRITICAL", "DOCKER_ENABLE_SECURITY / SECURITY_ENABLELOGIN",
            "Authentication is disabled or unset; anyone reaching the service can run PDF/OCR/LibreOffice tools.",
            "Set DOCKER_ENABLE_SECURITY=true and SECURITY_ENABLELOGIN=true.")

    # 2. Initial admin password hygiene
    init_pw = env.get("SECURITY_INITIALLOGIN_PASSWORD", "")
    init_user = env.get("SECURITY_INITIALLOGIN_USERNAME", "admin")
    if sec_on and (init_pw.strip().lower() in WEAK_SECRETS or len(init_pw.strip()) < 12):
        add("SPDF-002", "CRITICAL", "SECURITY_INITIALLOGIN_PASSWORD",
            f"Initial login password for user '{init_user}' is default, empty, or shorter than 12 characters.",
            "Set a high-entropy SECURITY_INITIALLOGIN_PASSWORD (>= 16 chars) and rotate after first login.")

    # 3. CSRF protection
    if as_bool(env.get("SECURITY_CSRFDISABLED"), False):
        add("SPDF-003", "CRITICAL", "SECURITY_CSRFDISABLED",
            "CSRF protection is explicitly disabled, allowing cross-site state-changing requests.",
            "Remove SECURITY_CSRFDISABLED or set SECURITY_CSRFDISABLED=false.")

    # 4. OAuth2 secret & auto-create
    if as_bool(env.get("SECURITY_OAUTH2_ENABLED"), False):
        csec = env.get("SECURITY_OAUTH2_CLIENTSECRET", "")
        if csec.strip().lower() in WEAK_SECRETS or len(csec.strip()) < 16:
            add("SPDF-004", "HIGH", "SECURITY_OAUTH2_CLIENTSECRET",
                "OAuth2 is enabled but client secret is weak, placeholder, or missing.",
                "Provision a random OAuth2 client secret (>= 24 chars) from your IdP.")
        if as_bool(env.get("SECURITY_OAUTH2_AUTOCREATEUSER"), False):
            add("SPDF-005", "MEDIUM", "SECURITY_OAUTH2_AUTOCREATEUSER",
                "OAuth2 autoCreateUser is enabled; verify IdP-side group/domain restrictions.",
                "Restrict allowed users at the IdP or disable SECURITY_OAUTH2_AUTOCREATEUSER.")
        issuer = env.get("SECURITY_OAUTH2_ISSUER", "")
        if issuer:
            try:
                u = urlparse(issuer)
                if u.scheme not in ("http", "https") or not u.hostname:
                    add("SPDF-006", "HIGH", "SECURITY_OAUTH2_ISSUER",
                        f"OAuth2 issuer URL '{issuer}' is missing a valid scheme or hostname.",
                        "Provide a valid https:// OIDC issuer URL.")
                elif u.scheme != "https" and not is_local_host(u.hostname):
                    add("SPDF-006", "HIGH", "SECURITY_OAUTH2_ISSUER",
                        f"OAuth2 issuer uses non-HTTPS scheme '{u.scheme}' for remote host '{u.hostname}'.",
                        "Use an https:// OIDC issuer URL.")
            except ValueError:
                add("SPDF-006", "HIGH", "SECURITY_OAUTH2_ISSUER",
                    "OAuth2 issuer URL is malformed.",
                    "Provide a valid https:// OIDC issuer URL.")

    # 5. Custom HTML / XSS surface
    if as_bool(env.get("SYSTEM_CUSTOMHTMLFILES"), False):
        add("SPDF-007", "HIGH", "SYSTEM_CUSTOMHTMLFILES",
            "Custom HTML file injection is enabled, expanding XSS/template injection surface.",
            "Disable SYSTEM_CUSTOMHTMLFILES=false unless custom templates are strictly read-only.")

    # 6. Brute-force lockout threshold
    attempts_raw = env.get("SECURITY_LOGINATTEMPTCOUNT")
    if attempts_raw is not None and attempts_raw.strip() != "":
        try:
            att = int(attempts_raw.strip())
            if att <= 0 or att > 10:
                add("SPDF-008", "MEDIUM", "SECURITY_LOGINATTEMPTCOUNT",
                    f"Login attempt lockout threshold is {att} (disabled or too permissive).",
                    "Set SECURITY_LOGINATTEMPTCOUNT between 3 and 5.")
        except ValueError:
            add("SPDF-008", "MEDIUM", "SECURITY_LOGINATTEMPTCOUNT",
                f"Invalid integer for SECURITY_LOGINATTEMPTCOUNT: '{attempts_raw}'.",
                "Set SECURITY_LOGINATTEMPTCOUNT to an integer such as 5.")

    # 7. Root URL & OAuth2 Redirect URI HTTPS checks (evaluated independently)
    for url_key in ("SYSTEM_ROOTURIPATH", "SECURITY_OAUTH2_CLIENT_REDIRECTURI"):
        raw_uri = env.get(url_key, "").strip()
        if raw_uri and "://" in raw_uri:
            try:
                u = urlparse(raw_uri)
                if u.scheme not in ("http", "https") or not u.hostname:
                    add("SPDF-009", "MEDIUM", url_key, f"Malformed URL value '{raw_uri}'.", "Fix URL syntax.")
                elif u.scheme == "http" and not is_local_host(u.hostname):
                    add("SPDF-009", "HIGH", url_key,
                        f"External URL '{raw_uri}' uses plaintext HTTP.",
                        "Serve Stirling-PDF behind TLS and use https:// URLs.")
            except ValueError:
                add("SPDF-009", "MEDIUM", url_key, "Malformed URL value.", "Fix URL syntax.")

    # 8. Metrics / Analytics exposure
    if as_bool(env.get("METRICS_ENABLED"), True) and not sec_on:
        add("SPDF-010", "MEDIUM", "METRICS_ENABLED",
            "Prometheus metrics are enabled without authentication.",
            "Set METRICS_ENABLED=false or restrict /api/v1/info/status at reverse proxy.")
    if as_bool(env.get("SYSTEM_ENABLEANALYTICS"), False):
        add("SPDF-011", "LOW", "SYSTEM_ENABLEANALYTICS",
            "Telemetry/analytics reporting is enabled.",
            "Set SYSTEM_ENABLEANALYTICS=false for air-gapped or privacy-strict deployments.")

    penalty = sum(SEV_WEIGHT.get(f["severity"], 0) for f in findings)
    score = max(0, 100 - penalty)
    return {
        "tool": "stirling-pdf-env-sec-auditor",
        "score": score,
        "status": "PASS" if score >= 80 and not any(f["severity"] == "CRITICAL" for f in findings) else "FAIL",
        "finding_count": len(findings),
        "findings": findings,
    }

def self_test() -> None:
    insecure = """
    export DOCKER_ENABLE_SECURITY=false
    SECURITY_ENABLELOGIN=false # disabled
    SECURITY_CSRFDISABLED="true"
    SECURITY_OAUTH2_ENABLED=true
    SECURITY_OAUTH2_CLIENTSECRET="changeme"
    SECURITY_OAUTH2_ISSUER=http://auth.example.com/realms/main
    SYSTEM_CUSTOMHTMLFILES=true
    SECURITY_LOGINATTEMPTCOUNT=0
    SYSTEM_ENABLEANALYTICS=true
    """
    r_bad = audit_env(parse_dotenv(insecure))
    rules_bad = {f["rule"] for f in r_bad["findings"]}
    for must in ("SPDF-001", "SPDF-003", "SPDF-004", "SPDF-006", "SPDF-007", "SPDF-008", "SPDF-010", "SPDF-011"):
        assert must in rules_bad, f"Missing expected rule {must}: {rules_bad}"
    assert r_bad["status"] == "FAIL"

    secure = """
    DOCKER_ENABLE_SECURITY=true
    SECURITY_ENABLELOGIN=true
    SECURITY_INITIALLOGIN_USERNAME="ops_admin"
    SECURITY_INITIALLOGIN_PASSWORD="V3ry$tr0ng!Random#Pass2026"
    SECURITY_CSRFDISABLED=false
    SECURITY_OAUTH2_ENABLED=true
    SECURITY_OAUTH2_CLIENTSECRET="9f8e7d6c5b4a3210fedcba9876543210"
    SECURITY_OAUTH2_ISSUER="https://idp.company.internal/oidc"
    SECURITY_OAUTH2_AUTOCREATEUSER=false
    SYSTEM_CUSTOMHTMLFILES=false
    SECURITY_LOGINATTEMPTCOUNT=5
    METRICS_ENABLED=false
    SYSTEM_ENABLEANALYTICS=false
    """
    r_ok = audit_env(parse_dotenv(secure))
    assert r_ok["finding_count"] == 0 and r_ok["score"] == 100 and r_ok["status"] == "PASS", r_ok

    # Edge case: malformed URL should not crash
    edge = "DOCKER_ENABLE_SECURITY=true\nSECURITY_INITIALLOGIN_PASSWORD=SuperSecurePassword1234!\nSECURITY_OAUTH2_ENABLED=true\nSECURITY_OAUTH2_CLIENTSECRET=abcdef1234567890abcdef12\nSECURITY_OAUTH2_ISSUER=http://[::1:bad"
    r_edge = audit_env(parse_dotenv(edge))
    assert any(f["rule"] == "SPDF-006" for f in r_edge["findings"])
    print(f"STIRLING_PDF SELF-TEST PASS: bad_findings={r_bad['finding_count']} bad_score={r_bad['score']} ok_score={r_ok['score']}")

def main() -> None:
    ap = argparse.ArgumentParser(description="Audit Stirling-PDF .env security configuration")
    ap.add_argument("env_file", nargs="?", help="Path to .env file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.env_file:
        ap.error("Provide an env_file or --self-test")
    res = audit_env(parse_dotenv(Path(args.env_file).read_text(encoding="utf-8")))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(0 if res["status"] == "PASS" else 1)

if __name__ == "__main__":
    main()
