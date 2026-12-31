#!/usr/bin/env python3
"""Snipe-IT .env Asset Management Security Auditor (Batch 70 P05)."""
from __future__ import annotations
import argparse
import base64
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "db", "mysql", "mariadb", "postgres"}
WEAK_SECRETS = {
    "", "changeme", "secret", "password", "snipeit", "snipe_it", "root",
    "123456", "12345678", "admin", "your_password_here", "somerandomstring",
    "change_me", "test", "default",
}


def parse_dotenv(text: str) -> Dict[str, Tuple[str, int]]:
    """Quote-aware dotenv parser preserving line numbers and stripping unquoted inline comments."""
    env: Dict[str, Tuple[str, int]] = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key:
            continue
        if val and val[0] in ("'", '"'):
            quote = val[0]
            out = []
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
            parsed = "".join(out)
        else:
            # Strip unquoted inline comment starting with whitespace + '#'
            idx = val.find(" #")
            if idx == -1:
                idx = val.find("\t#")
            if idx != -1:
                val = val[:idx].strip()
            parsed = val
        env[key] = (parsed, lineno)
    return env


def _is_truthy(v: str) -> bool:
    return v.strip().lower() in {"1", "true", "yes", "on"}


def _is_falsy(v: str) -> bool:
    return v.strip().lower() in {"0", "false", "no", "off"}


def _is_local_host(host: str) -> bool:
    h = host.strip().lower().strip("[]")
    return h in LOCAL_HOSTS or h.endswith(".local")


def audit_snipeit_env(text: str) -> List[Dict[str, object]]:
    env = parse_dotenv(text)
    findings: List[Dict[str, object]] = []

    def add(rule: str, severity: str, key: str, line: int, msg: str, remediation: str) -> None:
        findings.append({
            "rule": rule, "severity": severity, "key": key,
            "line": line, "message": msg, "remediation": remediation,
        })

    # 1. APP_DEBUG
    if "APP_DEBUG" in env and _is_truthy(env["APP_DEBUG"][0]):
        add("SNIPE-001", "CRITICAL", "APP_DEBUG", env["APP_DEBUG"][1],
            "APP_DEBUG=true exposes Laravel stack traces, environment variables, and DB credentials.",
            "Set APP_DEBUG=false in production.")

    # 2. APP_KEY strength
    if "APP_KEY" not in env or not env["APP_KEY"][0].strip():
        add("SNIPE-002", "CRITICAL", "APP_KEY", 0,
            "APP_KEY is missing or empty; Laravel session/cookie encryption cannot be trusted.",
            "Run `php artisan key:generate` to populate a 32-byte base64 APP_KEY.")
    else:
        ak, ln = env["APP_KEY"]
        low = ak.strip().lower()
        weak_key = low in WEAK_SECRETS or "changeme" in low or "example" in low
        if not weak_key:
            if low.startswith("base64:"):
                try:
                    raw_k = base64.b64decode(ak[7:], validate=True)
                    if len(raw_k) < 32:
                        weak_key = True
                except Exception:
                    weak_key = True
            elif len(ak) < 32:
                weak_key = True
        if weak_key:
            add("SNIPE-002", "CRITICAL", "APP_KEY", ln,
                "APP_KEY is weak, malformed, or uses a placeholder value.",
                "Generate a cryptographically random 32-byte key via `php artisan key:generate`.")

    # 3. APP_URL scheme
    if "APP_URL" in env:
        url_val, ln = env["APP_URL"]
        try:
            u = urlparse(url_val)
            host = u.hostname or ""
            if u.scheme.lower() == "http" and not _is_local_host(host):
                add("SNIPE-003", "HIGH", "APP_URL", ln,
                    f"APP_URL uses plaintext HTTP for non-local host '{host}'.",
                    "Serve Snipe-IT over HTTPS and set APP_URL=https://...")
            elif u.scheme.lower() not in {"http", "https"}:
                add("SNIPE-003", "MEDIUM", "APP_URL", ln,
                    f"APP_URL has unexpected or missing scheme: '{url_val}'.",
                    "Set APP_URL to a valid https:// origin.")
        except ValueError:
            add("SNIPE-003", "MEDIUM", "APP_URL", ln,
                f"APP_URL could not be parsed as a valid URL: '{url_val}'.",
                "Set APP_URL to a valid https:// origin.")

    # 4. Cookie security flags
    if "SECURE_COOKIES" not in env or not _is_truthy(env["SECURE_COOKIES"][0]):
        ln = env["SECURE_COOKIES"][1] if "SECURE_COOKIES" in env else 0
        add("SNIPE-004", "HIGH", "SECURE_COOKIES", ln,
            "SECURE_COOKIES is not enabled; session cookies may be sent over unencrypted HTTP.",
            "Set SECURE_COOKIES=true when running behind HTTPS.")
    if "COOKIE_SAMESITE" in env:
        ss, ln = env["COOKIE_SAMESITE"]
        if ss.strip().lower() == "none" and not ("SECURE_COOKIES" in env and _is_truthy(env["SECURE_COOKIES"][0])):
            add("SNIPE-005", "HIGH", "COOKIE_SAMESITE", ln,
                "COOKIE_SAMESITE=none without SECURE_COOKIES=true weakens CSRF protection.",
                "Use COOKIE_SAMESITE=lax (or strict) with SECURE_COOKIES=true.")

    # 5. Database credentials & remote TLS
    db_pw, db_pw_ln = env.get("DB_PASSWORD", ("", 0))
    if db_pw.strip().lower() in WEAK_SECRETS or len(db_pw.strip()) < 8:
        add("SNIPE-006", "CRITICAL", "DB_PASSWORD", db_pw_ln,
            "DB_PASSWORD is empty, shorter than 8 characters, or uses a weak/default secret.",
            "Use a unique high-entropy database password (>= 16 chars).")
    db_host, db_host_ln = env.get("DB_HOST", ("127.0.0.1", 0))
    if not _is_local_host(db_host):
        db_ssl = env.get("DB_SSL", ("false", 0))[0]
        if not _is_truthy(db_ssl):
            add("SNIPE-007", "MEDIUM", "DB_SSL", db_host_ln,
                f"Remote database host '{db_host}' is configured without DB_SSL=true.",
                "Enable DB_SSL=true and configure DB_SSL_CA_PATH for encrypted DB transport.")

    # 6. Wildcard trusted proxies
    if "APP_TRUSTED_PROXIES" in env and env["APP_TRUSTED_PROXIES"][0].strip() in {"*", "**"}:
        add("SNIPE-008", "MEDIUM", "APP_TRUSTED_PROXIES", env["APP_TRUSTED_PROXIES"][1],
            "APP_TRUSTED_PROXIES=* trusts arbitrary X-Forwarded-For/Host headers.",
            "Restrict APP_TRUSTED_PROXIES to exact reverse-proxy IP/CIDR ranges.")

    # 7. Private filesystem exposed as public or backup deletion enabled
    if "PRIVATE_FILESYSTEM_DISK" in env and env["PRIVATE_FILESYSTEM_DISK"][0].strip().lower() == "public":
        add("SNIPE-009", "HIGH", "PRIVATE_FILESYSTEM_DISK", env["PRIVATE_FILESYSTEM_DISK"][1],
            "PRIVATE_FILESYSTEM_DISK=public may expose sensitive asset invoices/EULAs publicly.",
            "Set PRIVATE_FILESYSTEM_DISK=local (or private S3 bucket).")

    # 8. Login brute-force throttling
    if "LOGIN_MAX_ATTEMPTS" in env:
        val, ln = env["LOGIN_MAX_ATTEMPTS"]
        try:
            if int(val) <= 0 or int(val) > 15:
                add("SNIPE-010", "MEDIUM", "LOGIN_MAX_ATTEMPTS", ln,
                    f"LOGIN_MAX_ATTEMPTS={val} weakens brute-force protection.",
                    "Set LOGIN_MAX_ATTEMPTS between 3 and 10.")
        except ValueError:
            add("SNIPE-010", "LOW", "LOGIN_MAX_ATTEMPTS", ln,
                f"LOGIN_MAX_ATTEMPTS='{val}' is not an integer.", "Set LOGIN_MAX_ATTEMPTS=5.")

    return findings


def run_self_test() -> None:
    vuln_env = """
APP_ENV=production
APP_DEBUG=true # forgot to turn off
APP_KEY="ChangeMe"
APP_URL=http://assets.corp.example.com
SECURE_COOKIES=false
DB_HOST=10.20.30.40
DB_PASSWORD="secret"
APP_TRUSTED_PROXIES=*
PRIVATE_FILESYSTEM_DISK=public
LOGIN_MAX_ATTEMPTS=100
"""
    f1 = audit_snipeit_env(vuln_env)
    rules1 = {f["rule"] for f in f1}
    expected = {"SNIPE-001", "SNIPE-002", "SNIPE-003", "SNIPE-004", "SNIPE-006", "SNIPE-007", "SNIPE-008", "SNIPE-009", "SNIPE-010"}
    assert expected.issubset(rules1), f"Missing rules: {expected - rules1}"

    # Hardened config with '#' inside quoted DB_PASSWORD
    good_key = "base64:" + base64.b64encode(b"0123456789abcdef0123456789abcdef").decode()
    hard_env = f"""
APP_ENV=production
APP_DEBUG=false
APP_KEY={good_key}
APP_URL=https://assets.corp.example.com
SECURE_COOKIES=true
COOKIE_SAMESITE=lax
DB_HOST=10.20.30.40
DB_SSL=true
DB_PASSWORD="Strong#Pass#With#Hash2026!"
APP_TRUSTED_PROXIES=10.0.0.10/32
PRIVATE_FILESYSTEM_DISK=local
LOGIN_MAX_ATTEMPTS=5
"""
    f2 = audit_snipeit_env(hard_env)
    assert len(f2) == 0, f"Expected 0 findings on hardened config, got: {f2}"
    print(f"SELF-TEST PASS: vulnerable={len(f1)} findings, hardened=0 findings")


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit Snipe-IT .env configuration for security risks.")
    ap.add_argument("env_file", nargs="?", help="Path to Snipe-IT .env file")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    ap.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.env_file:
        ap.print_help()
        return 1
    try:
        text = Path(args.env_file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading {args.env_file}: {exc}", file=sys.stderr)
        return 1
    findings = audit_snipeit_env(text)
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} ({f['key']} L{f['line']}): {f['message']}")
        if not findings:
            print("OK: No Snipe-IT .env security issues detected.")
    return 2 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
