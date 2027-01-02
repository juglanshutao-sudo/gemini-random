#!/usr/bin/env python3
"""Offline security auditor for Leantime .env configuration files."""
import argparse
import json
import re
import sys
from urllib.parse import urlparse

WEAK_SECRETS = {"", "changeme", "change_me", "secret", "password", "123456", "leantime", "default", "replace_me", "your_secret_here"}
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}
WILDCARD_PROXIES = {"*", "0.0.0.0/0", "::/0", "0.0.0.0"}


def _strip_inline_comment(val: str) -> str:
    if not val:
        return ""
    if val[0] in ("'", '"'):
        q = val[0]
        out, i, escaped = [], 1, False
        while i < len(val):
            ch = val[i]
            if escaped:
                out.append(ch)
                escaped = False
            elif ch == "\\" and q == '"':
                escaped = True
            elif ch == q:
                return "".join(out)
            else:
                out.append(ch)
            i += 1
        return "".join(out)
    # Unquoted: strip trailing # comment preceded by whitespace
    m = re.search(r"\s+#", val)
    return (val[: m.start()] if m else val).strip()


def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        if key:
            env[key] = _strip_inline_comment(val.strip())
    return env


def _is_true(val: str) -> bool:
    return val.strip().lower() in ("1", "true", "yes", "on")


def _is_false(val: str) -> bool:
    return val.strip().lower() in ("0", "false", "no", "off")


def audit_leantime_env(text: str) -> dict:
    env = parse_env(text)
    findings = []

    def add(rule_id, severity, key, message, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "key": key,
            "message": message, "remediation": remediation,
        })

    # LT-001: Debug mode enabled
    if _is_true(env.get("LEAN_DEBUG", "0")):
        add("LT-001", "HIGH", "LEAN_DEBUG",
            "Debug mode is enabled, exposing stack traces and environment internals.",
            "Set LEAN_DEBUG=0 in production.")

    # LT-002: Weak or missing session password
    sess_pw = env.get("LEAN_SESSION_PASSWORD", "")
    if sess_pw.lower() in WEAK_SECRETS or len(sess_pw) < 24:
        add("LT-002", "CRITICAL", "LEAN_SESSION_PASSWORD",
            f"Session signing secret is weak or too short (length={len(sess_pw)}).",
            "Generate a cryptographically random >=32-char secret for LEAN_SESSION_PASSWORD.")

    # LT-003: Weak database password
    db_pw = env.get("LEAN_DB_PASSWORD", "")
    if db_pw.lower() in WEAK_SECRETS or len(db_pw) < 12:
        add("LT-003", "CRITICAL", "LEAN_DB_PASSWORD",
            "Database password is weak, placeholder, or shorter than 12 characters.",
            "Use a strong unique >=16-char password for LEAN_DB_PASSWORD.")

    # LT-004: Insecure HTTP or schemeless LEAN_APP_URL on non-loopback host
    app_url = env.get("LEAN_APP_URL", "").strip()
    if app_url:
        try:
            parsed = urlparse(app_url)
            host = (parsed.hostname or "").lower()
            is_loopback = host in LOOPBACK_HOSTS or host.startswith("127.")
            if not parsed.scheme:
                add("LT-004", "HIGH", "LEAN_APP_URL",
                    f"Application URL '{app_url}' lacks an explicit https:// scheme.",
                    "Serve Leantime over HTTPS and set LEAN_APP_URL=https://...")
            elif parsed.scheme == "http" and not is_loopback:
                add("LT-004", "HIGH", "LEAN_APP_URL",
                    f"Application URL '{app_url}' uses plaintext HTTP on non-loopback host '{host}'.",
                    "Serve Leantime over HTTPS and set LEAN_APP_URL=https://...")
            elif parsed.scheme not in ("http", "https"):
                add("LT-004", "MEDIUM", "LEAN_APP_URL",
                    f"Unexpected URL scheme '{parsed.scheme}' in LEAN_APP_URL '{app_url}'.",
                    "Provide a valid https:// URL for LEAN_APP_URL.")
        except ValueError:
            add("LT-004", "MEDIUM", "LEAN_APP_URL",
                f"Malformed LEAN_APP_URL value '{app_url}'.",
                "Provide a valid https:// URL for LEAN_APP_URL.")

    # LT-005: Session cookie Secure flag disabled
    if "LEAN_SESSION_SECURE" in env and _is_false(env["LEAN_SESSION_SECURE"]):
        add("LT-005", "HIGH", "LEAN_SESSION_SECURE",
            "LEAN_SESSION_SECURE is disabled; session cookies may be transmitted over plaintext HTTP.",
            "Set LEAN_SESSION_SECURE=true behind HTTPS.")

    # LT-006: Wildcard trusted proxies (including comma-separated lists)
    proxies_raw = env.get("LEAN_TRUSTED_PROXIES", "").strip()
    proxy_tokens = [tok.strip() for tok in proxies_raw.split(",") if tok.strip()]
    bad_proxies = [tok for tok in proxy_tokens if tok in WILDCARD_PROXIES]
    if bad_proxies:
        add("LT-006", "HIGH", "LEAN_TRUSTED_PROXIES",
            f"Overly broad trusted proxy specification '{', '.join(bad_proxies)}' allows X-Forwarded-For spoofing.",
            "Restrict LEAN_TRUSTED_PROXIES to exact reverse-proxy IP/CIDR ranges.")

    # LT-007: Unencrypted SMTP transport
    smtp_host = env.get("LEAN_EMAIL_SMTP_HOSTS", "").strip()
    smtp_sec = env.get("LEAN_EMAIL_SMTP_SECURITY", "").strip().upper()
    smtp_auto_tls = env.get("LEAN_EMAIL_SMTP_AUTO_TLS", "true")
    if smtp_host and smtp_sec not in ("TLS", "SSL", "STARTTLS") and _is_false(smtp_auto_tls):
        add("LT-007", "MEDIUM", "LEAN_EMAIL_SMTP_SECURITY",
            "SMTP is configured without TLS/SSL and auto-TLS is disabled.",
            "Set LEAN_EMAIL_SMTP_SECURITY=TLS and LEAN_EMAIL_SMTP_AUTO_TLS=true.")

    # LT-008: Open public registration
    if _is_true(env.get("LEAN_ALLOW_REGISTRATION", "false")):
        add("LT-008", "MEDIUM", "LEAN_ALLOW_REGISTRATION",
            "Self-service user registration is enabled on a project management instance.",
            "Disable LEAN_ALLOW_REGISTRATION unless public signups are explicitly intended.")

    sev_weight = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(sev_weight[f["severity"]] for f in findings))
    return {"score": score, "passed": len(findings) == 0, "finding_count": len(findings), "findings": findings}


def run_self_test():
    insecure = """
    export LEAN_DEBUG=1 # debug on
    LEAN_SESSION_PASSWORD="changeme"
    LEAN_DB_PASSWORD=leantime
    LEAN_APP_URL=http://pm.example.com
    LEAN_SESSION_SECURE=false
    LEAN_TRUSTED_PROXIES=10.0.0.1, 0.0.0.0/0
    LEAN_EMAIL_SMTP_HOSTS=smtp.example.com
    LEAN_EMAIL_SMTP_SECURITY=none
    LEAN_EMAIL_SMTP_AUTO_TLS=false
    LEAN_ALLOW_REGISTRATION=true
    """
    r_bad = audit_leantime_env(insecure)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {"LT-001", "LT-002", "LT-003", "LT-004", "LT-005", "LT-006", "LT-007", "LT-008"}
    assert ids == expected, f"Expected {expected}, got {ids}"

    secure = """
    LEAN_DEBUG=0
    LEAN_SESSION_PASSWORD="r9$K2vX8#mQ4!pL7@wN1&zT6^bY3*cH5"
    LEAN_DB_PASSWORD="StrongDb#Pass2027!xQ"
    LEAN_APP_URL="https://pm.example.com"
    LEAN_SESSION_SECURE=true
    LEAN_TRUSTED_PROXIES="10.0.0.10, 10.0.0.11"
    LEAN_EMAIL_SMTP_HOSTS="smtp.example.com"
    LEAN_EMAIL_SMTP_SECURITY=TLS
    LEAN_EMAIL_SMTP_AUTO_TLS=true
    LEAN_ALLOW_REGISTRATION=false
    """
    r_ok = audit_leantime_env(secure)
    assert r_ok["passed"] and r_ok["score"] == 100, f"Expected clean pass, got {r_ok}"

    # Edge case: 127.0.0.0/8 loopback HTTP is allowed, schemeless URL is flagged
    local_ok = """
    LEAN_DEBUG=0
    LEAN_SESSION_PASSWORD="r9$K2vX8#mQ4!pL7@wN1&zT6^bY3*cH5"
    LEAN_DB_PASSWORD="StrongDb#Pass2027!xQ"
    LEAN_APP_URL=http://127.0.0.2:8080
    """
    r_loc = audit_leantime_env(local_ok)
    assert r_loc["passed"], f"Loopback HTTP should pass: {r_loc}"

    schemeless = """
    LEAN_DEBUG=0
    LEAN_SESSION_PASSWORD="r9$K2vX8#mQ4!pL7@wN1&zT6^bY3*cH5"
    LEAN_DB_PASSWORD="StrongDb#Pass2027!xQ"
    LEAN_APP_URL=pm.example.com
    """
    r_sch = audit_leantime_env(schemeless)
    assert {f["rule_id"] for f in r_sch["findings"]} == {"LT-004"}, f"Expected LT-004 for schemeless URL, got {r_sch}"
    print("LEANTIME AUDITOR SELF-TEST PASS (8 rules + schemeless URL & proxy list edge cases)")


def main():
    ap = argparse.ArgumentParser(description="Audit Leantime .env configuration for security risks.")
    ap.add_argument("file", nargs="?", help="Path to .env file")
    ap.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.file:
        ap.error("Provide a .env file path or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_leantime_env(fh.read())
    print(json.dumps(res, indent=2))
    sys.exit(0 if res["passed"] else 1)


if __name__ == "__main__":
    main()
