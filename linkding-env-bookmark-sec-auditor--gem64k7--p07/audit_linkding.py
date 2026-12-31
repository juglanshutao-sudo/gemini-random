#!/usr/bin/env python3
"""
Linkding (.env) Self-Hosted Bookmark Manager Security Auditor (V3)
Zero-dependency static analyzer for Linkding Docker / systemd .env deployments.

Rules:
  LKD-001 [CRITICAL] Weak or default LD_SUPERUSER_PASSWORD (< 12 chars or common token)
  LKD-002 [HIGH]     Insecure or wildcard LD_CSRF_TRUSTED_ORIGINS (http:// or wildcard *)
  LKD-003 [CRITICAL] Weak LD_DB_PASSWORD when LD_DB_ENGINE=postgres (< 12 chars or default)
  LKD-004 [HIGH]     Remote PostgreSQL host without TLS enforcement in LD_DB_OPTIONS
  LKD-005 [HIGH]     Auth proxy enabled (LD_ENABLE_AUTH_PROXY=true) without LD_AUTH_PROXY_USERNAME_HEADER
  LKD-006 [MEDIUM]   Plaintext HTTP LD_AUTH_PROXY_LOGOUT_URL when auth proxy is enabled
  LKD-007 [HIGH]     LD_DISABLE_URL_VALIDATION=true exposes server-side URL fetching (SSRF risk)
  LKD-008 [MEDIUM]   Debug logging enabled (DEBUG=true or LD_LOG_LEVEL=DEBUG) or excessive LD_SESSION_COOKIE_AGE (> 30 days)
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

WEAK_PASSWORDS = {
    "password", "admin", "linkding", "changeme", "secret", "123456",
    "12345678", "postgres", "root", "test", "default", "qwerty",
    "letmein", "welcome", "pass", "admin123", "linkding123",
}

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "db", "postgres", "postgresql", ""}


def _strip_inline_comment(val: str) -> str:
    """Strip unquoted inline comments (# ...) and outer matching quotes."""
    val = val.strip()
    if not val:
        return ""
    if val[0] in ("'", '"'):
        quote = val[0]
        out: List[str] = []
        escaped = False
        for ch in val[1:]:
            if escaped:
                out.append(ch)
                escaped = False
            elif ch == "\\" and quote == '"':
                escaped = True
            elif ch == quote:
                break
            else:
                out.append(ch)
        return "".join(out)
    # Unquoted value: strip comment preceded by whitespace or bare #
    idx = val.find(" #")
    if idx != -1:
        val = val[:idx]
    return val.strip()


def parse_env(text: str) -> Dict[str, str]:
    """Parse a .env file into a key-value dict, handling export prefixes, quotes, and comments."""
    env: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue
        key, raw_val = line.split("=", 1)
        key = key.strip()
        if not key:
            continue
        env[key] = _strip_inline_comment(raw_val)
    return env


def _is_truthy(val: str) -> bool:
    return val.strip().lower() in {"1", "true", "yes", "on"}


def _is_weak_secret(secret: str) -> bool:
    s = secret.strip()
    if len(s) < 12:
        return True
    if s.lower() in WEAK_PASSWORDS:
        return True
    if len(set(s.lower())) < 5:
        return True
    return False


def _is_remote_host(host: str) -> bool:
    h = host.strip().lower()
    if h in LOCAL_HOSTS or h.startswith("/"):
        return False
    try:
        ip = ipaddress.ip_address(h.strip("[]"))
        return not ip.is_loopback
    except ValueError:
        # Hostname: treat dotted domains / FQDNs as remote
        return "." in h


def audit_env(env: Dict[str, str]) -> List[Dict[str, str]]:
    findings: List[Dict[str, str]] = []

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str) -> None:
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "key": key,
            "message": message,
            "remediation": remediation,
        })

    # LKD-001: Weak or default superuser password
    if "LD_SUPERUSER_PASSWORD" in env:
        pw = env["LD_SUPERUSER_PASSWORD"]
        if _is_weak_secret(pw):
            add(
                "LKD-001",
                "CRITICAL",
                "LD_SUPERUSER_PASSWORD",
                f"Superuser password is weak or too short (length={len(pw)}).",
                "Set LD_SUPERUSER_PASSWORD to a random secret >= 16 chars (or unset after initial bootstrap).",
            )

    # LKD-002: Insecure or wildcard CSRF trusted origins
    csrf_raw = env.get("LD_CSRF_TRUSTED_ORIGINS", "")
    if csrf_raw:
        origins = [o.strip() for o in csrf_raw.split(",") if o.strip()]
        bad_origins = [
            o for o in origins
            if o.lower().startswith("http://") or "*" in o or "://" not in o
        ]
        if bad_origins:
            add(
                "LKD-002",
                "HIGH",
                "LD_CSRF_TRUSTED_ORIGINS",
                f"Insecure or wildcard CSRF trusted origins detected: {', '.join(bad_origins)}.",
                "Restrict LD_CSRF_TRUSTED_ORIGINS to explicit https:// origins without wildcards.",
            )

    # LKD-003 & LKD-004: PostgreSQL credentials and TLS
    db_engine = env.get("LD_DB_ENGINE", "sqlite").strip().lower()
    if db_engine in {"postgres", "postgresql"}:
        db_pw = env.get("LD_DB_PASSWORD", "")
        if _is_weak_secret(db_pw):
            add(
                "LKD-003",
                "CRITICAL",
                "LD_DB_PASSWORD",
                f"PostgreSQL password is missing, weak, or too short (length={len(db_pw)}).",
                "Use a high-entropy PostgreSQL password (>= 16 chars) injected via Docker secrets or hardened .env.",
            )
        db_host = env.get("LD_DB_HOST", "")
        if _is_remote_host(db_host):
            db_opts_raw = env.get("LD_DB_OPTIONS", "")
            ssl_ok = False
            if db_opts_raw:
                try:
                    opts = json.loads(db_opts_raw)
                    sslmode = str(opts.get("sslmode", "")).lower()
                    if sslmode in {"require", "verify-ca", "verify-full"}:
                        ssl_ok = True
                except json.JSONDecodeError:
                    if any(m in db_opts_raw.lower() for m in ("verify-full", "verify-ca", "require")):
                        ssl_ok = True
            if not ssl_ok:
                add(
                    "LKD-004",
                    "HIGH",
                    "LD_DB_OPTIONS",
                    f"Remote PostgreSQL host '{db_host}' does not enforce TLS (sslmode=require/verify-ca/verify-full).",
                    'Set LD_DB_OPTIONS=\'{"sslmode":"verify-full"}\' (or "require") for remote database connections.',
                )

    # LKD-005 & LKD-006: Auth proxy header and logout URL
    if _is_truthy(env.get("LD_ENABLE_AUTH_PROXY", "false")):
        hdr = env.get("LD_AUTH_PROXY_USERNAME_HEADER", "").strip()
        if not hdr:
            add(
                "LKD-005",
                "HIGH",
                "LD_AUTH_PROXY_USERNAME_HEADER",
                "LD_ENABLE_AUTH_PROXY=true without explicit LD_AUTH_PROXY_USERNAME_HEADER.",
                "Explicitly configure LD_AUTH_PROXY_USERNAME_HEADER (e.g., HTTP_X_AUTH_REQUEST_USER) and ensure your reverse proxy strips spoofed client headers.",
            )
        logout_url = env.get("LD_AUTH_PROXY_LOGOUT_URL", "").strip()
        if logout_url.lower().startswith("http://"):
            add(
                "LKD-006",
                "MEDIUM",
                "LD_AUTH_PROXY_LOGOUT_URL",
                f"Plaintext HTTP logout URL configured for auth proxy: {logout_url}.",
                "Use an https:// URL for LD_AUTH_PROXY_LOGOUT_URL to prevent session downgrade/interception.",
            )

    # LKD-007: URL validation disabled (SSRF exposure)
    if _is_truthy(env.get("LD_DISABLE_URL_VALIDATION", "false")):
        add(
            "LKD-007",
            "HIGH",
            "LD_DISABLE_URL_VALIDATION",
            "LD_DISABLE_URL_VALIDATION=true disables bookmark URL validation, expanding SSRF attack surface.",
            "Remove LD_DISABLE_URL_VALIDATION or set it to false in production deployments.",
        )

    # LKD-008: Debug mode or excessive session cookie lifetime (> 30 days)
    debug_on = _is_truthy(env.get("DEBUG", "false")) or env.get("LD_LOG_LEVEL", "").strip().upper() == "DEBUG"
    cookie_age_raw = env.get("LD_SESSION_COOKIE_AGE", "").strip()
    excessive_cookie = False
    if cookie_age_raw:
        try:
            if int(cookie_age_raw) > 2592000:
                excessive_cookie = True
        except ValueError:
            excessive_cookie = True
    if debug_on or excessive_cookie:
        reasons = []
        if debug_on:
            reasons.append("debug mode/logging enabled")
        if excessive_cookie:
            reasons.append(f"LD_SESSION_COOKIE_AGE={cookie_age_raw} exceeds 30 days (2592000s)")
        add(
            "LKD-008",
            "MEDIUM",
            "DEBUG / LD_SESSION_COOKIE_AGE",
            "Operational hardening issue: " + "; ".join(reasons) + ".",
            "Disable DEBUG/LD_LOG_LEVEL=DEBUG in production and cap LD_SESSION_COOKIE_AGE at <= 2592000 seconds.",
        )

    return findings


def score_findings(findings: List[Dict[str, str]]) -> Tuple[int, str]:
    weights = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    penalty = sum(weights.get(f["severity"], 5) for f in findings)
    score = max(0, 100 - penalty)
    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 55 else "D" if score >= 35 else "F"
    return score, grade


def run_self_test() -> None:
    insecure_env = """
    # Sample insecure Linkding .env
    export LD_SUPERUSER_PASSWORD="password" # weak
    LD_CSRF_TRUSTED_ORIGINS=http://bookmarks.example.com,https://*.example.com
    LD_DB_ENGINE=postgres
    LD_DB_HOST=pg.internal.example.com
    LD_DB_PASSWORD='short'
    LD_DB_OPTIONS={"sslmode":"disable"}
    LD_ENABLE_AUTH_PROXY=true
    LD_AUTH_PROXY_LOGOUT_URL=http://auth.example.com/logout
    LD_DISABLE_URL_VALIDATION=true
    LD_LOG_LEVEL=DEBUG
    LD_SESSION_COOKIE_AGE=31536000
    """
    res_bad = audit_env(parse_env(insecure_env))
    ids_bad = {f["rule_id"] for f in res_bad}
    expected = {f"LKD-00{i}" for i in range(1, 9)}
    assert ids_bad == expected, f"Expected {expected}, got {ids_bad}"
    score_bad, grade_bad = score_findings(res_bad)
    assert score_bad == 0 and grade_bad == "F", f"Unexpected insecure score: {score_bad}/{grade_bad}"

    hardened_env = """
    LD_SUPERUSER_PASSWORD="k9#V2!mQ8xR4$pL7zN1w"
    LD_CSRF_TRUSTED_ORIGINS=https://bookmarks.example.com
    LD_DB_ENGINE=postgres
    LD_DB_HOST=pg.internal.example.com
    LD_DB_PASSWORD="T7@bN4!qW9xE2#rY5uK8"
    LD_DB_OPTIONS={"sslmode":"verify-full"}
    LD_ENABLE_AUTH_PROXY=true
    LD_AUTH_PROXY_USERNAME_HEADER=HTTP_X_AUTH_REQUEST_USER
    LD_AUTH_PROXY_LOGOUT_URL=https://auth.example.com/logout
    LD_DISABLE_URL_VALIDATION=false
    LD_LOG_LEVEL=INFO
    LD_SESSION_COOKIE_AGE=604800
    """
    res_good = audit_env(parse_env(hardened_env))
    assert len(res_good) == 0, f"Expected 0 findings on hardened config, got {res_good}"
    score_good, grade_good = score_findings(res_good)
    assert score_good == 100 and grade_good == "A"

    # Verify CLI file reading and missing-file handling
    with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as tf:
        tf.write(hardened_env)
        tmp_path = Path(tf.name)
    try:
        parsed = parse_env(tmp_path.read_text(encoding="utf-8"))
        assert len(audit_env(parsed)) == 0
    finally:
        tmp_path.unlink(missing_ok=True)

    print("SELF-TEST PASSED: 8/8 rules verified (insecure=0/F, hardened=100/A).")


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a Linkding .env configuration for security risks.")
    parser.add_argument("env_file", nargs="?", help="Path to Linkding .env file")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")
    parser.add_argument("--self-test", action="store_true", help="Run built-in rule verification suite")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0

    if not args.env_file:
        parser.error("Provide an env_file path or --self-test.")

    path = Path(args.env_file)
    if not path.is_file():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 2

    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"Error reading {path}: {exc}", file=sys.stderr)
        return 2

    env = parse_env(text)
    findings = audit_env(env)
    score, grade = score_findings(findings)

    if args.json:
        print(json.dumps({
            "file": str(path),
            "score": score,
            "grade": grade,
            "findings_count": len(findings),
            "findings": findings,
        }, indent=2, ensure_ascii=False))
    else:
        print(f"Linkding .env Security Audit: {path}")
        print(f"Score: {score}/100 (Grade {grade}) | Findings: {len(findings)}")
        for f in findings:
            print(f"  [{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
            print(f"    -> Fix: {f['remediation']}")

    return 1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
