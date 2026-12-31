#!/usr/bin/env python3
"""Firefly III (.env) Self-Hosted Personal Finance Security Auditor (offline)."""
import argparse
import base64
import json
import math
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

DEFAULT_WEAK_SECRETS = {
    "some_random_string_of_32_chars_exactly",
    "somerandomstringof32charsexactly",
    "changeme",
    "change_me",
    "secret",
    "password",
    "firefly",
    "replace_me",
    "base64:replace_me",
}


def parse_dotenv(text: str) -> dict[str, str]:
    """Quote-aware .env parser supporting export prefixes, escaped quotes, and inline comments."""
    env: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if re.match(r"^export\s+", line):
            line = re.sub(r"^export\s+", "", line, count=1).strip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key or not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key):
            continue
        if len(val) >= 2 and val[0] in ('"', "'"):
            quote = val[0]
            out = []
            i = 1
            escaped = False
            while i < len(val):
                ch = val[i]
                if escaped:
                    out.append(ch)
                    escaped = False
                elif ch == "\\" and quote == '"':
                    escaped = True
                elif ch == quote:
                    break
                else:
                    out.append(ch)
                i += 1
            env[key] = "".join(out)
        else:
            # Strip inline comment preceded by whitespace
            cleaned = re.split(r"\s+#", val, maxsplit=1)[0].strip()
            env[key] = cleaned
    return env


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq: dict[str, int] = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def is_loopback_host(host: str) -> bool:
    h = (host or "").strip().lower().strip("[]")
    return h in {"localhost", "127.0.0.1", "::1"} or h.startswith("127.")


def audit_firefly_env(env: dict[str, str]) -> list[dict]:
    findings: list[dict] = []

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "key": key,
            "message": message,
            "remediation": remediation,
        })

    # 1. APP_DEBUG enabled
    if env.get("APP_DEBUG", "false").strip().lower() in {"true", "1", "yes", "on"}:
        add(
            "FF3-001", "HIGH", "APP_DEBUG",
            "APP_DEBUG is enabled; stack traces and environment variables can leak to clients.",
            "Set APP_DEBUG=false in production.",
        )

    # 2. APP_KEY strength & length (Firefly III requires 32 chars or base64:32-byte key)
    app_key = env.get("APP_KEY", "").strip()
    if not app_key:
        add(
            "FF3-002", "CRITICAL", "APP_KEY",
            "APP_KEY is missing; encrypted financial fields and sessions are unprotected.",
            "Generate a random 32-char or base64: key via `php artisan key:generate`.",
        )
    elif app_key.lower().startswith("base64:"):
        b64_part = app_key[7:].strip()
        weak_b64 = False
        try:
            raw_bytes = base64.b64decode(b64_part, validate=True)
            if len(raw_bytes) != 32 or len(set(raw_bytes)) < 8:
                weak_b64 = True
        except Exception:
            weak_b64 = True
        if weak_b64 or app_key.lower() in DEFAULT_WEAK_SECRETS:
            add(
                "FF3-002", "CRITICAL", "APP_KEY",
                "APP_KEY with base64: prefix is invalid, does not decode to 32 bytes, or has low entropy.",
                "Generate a valid 32-byte random key via `php artisan key:generate`.",
            )
    elif app_key.lower() in DEFAULT_WEAK_SECRETS or len(app_key) < 32 or shannon_entropy(app_key) < 3.0:
        add(
            "FF3-002", "CRITICAL", "APP_KEY",
            "APP_KEY appears to be a default placeholder, too short (<32 chars), or low entropy.",
            "Replace APP_KEY with a cryptographically random 32-byte key.",
        )

    # 3. TRUSTED_PROXIES=*
    tp = env.get("TRUSTED_PROXIES", "").strip()
    if tp in {"*", "**"}:
        add(
            "FF3-003", "HIGH", "TRUSTED_PROXIES",
            f"TRUSTED_PROXIES={tp} trusts X-Forwarded-* headers from any source, enabling IP/host spoofing.",
            "Restrict TRUSTED_PROXIES to your reverse proxy CIDR or IP (e.g., 172.18.0.2).",
        )

    # 4. APP_URL over plaintext HTTP on non-loopback
    app_url = env.get("APP_URL", "").strip()
    if app_url:
        try:
            u = urlparse(app_url)
            if u.scheme == "http" and not is_loopback_host(u.hostname or ""):
                add(
                    "FF3-004", "HIGH", "APP_URL",
                    f"APP_URL uses plaintext HTTP on non-loopback host '{u.hostname}'.",
                    "Serve Firefly III over HTTPS and set APP_URL=https://<your-domain>.",
                )
        except ValueError:
            add(
                "FF3-004", "MEDIUM", "APP_URL",
                "APP_URL could not be parsed as a valid URL.",
                "Set APP_URL to a valid https:// origin.",
            )

    # 5. COOKIE_SECURE disabled or omitted when APP_URL uses HTTPS
    cookie_secure = env.get("COOKIE_SECURE", "").strip().lower()
    if cookie_secure in {"false", "0", "no"} or (not cookie_secure and app_url.lower().startswith("https://")):
        add(
            "FF3-005", "MEDIUM", "COOKIE_SECURE",
            "COOKIE_SECURE is disabled or omitted under HTTPS, risking unencrypted session cookie transmission.",
            "Set COOKIE_SECURE=true when behind HTTPS.",
        )

    # 6. DB_PASSWORD weak or empty (when non-sqlite)
    db_conn = env.get("DB_CONNECTION", "mysql").strip().lower()
    db_pass = env.get("DB_PASSWORD", "").strip()
    if db_conn != "sqlite":
        if not db_pass or db_pass.lower() in DEFAULT_WEAK_SECRETS or len(db_pass) < 12:
            add(
                "FF3-006", "HIGH", "DB_PASSWORD",
                f"DB_PASSWORD for '{db_conn}' is missing, default, or shorter than 12 characters.",
                "Use a strong unique database password (>=16 chars).",
            )

    # 7. STATIC_CRON_TOKEN weak when configured
    cron_tok = env.get("STATIC_CRON_TOKEN", "").strip()
    if cron_tok and (len(cron_tok) != 32 or cron_tok.lower() in DEFAULT_WEAK_SECRETS or shannon_entropy(cron_tok) < 3.0):
        add(
            "FF3-007", "MEDIUM", "STATIC_CRON_TOKEN",
            "STATIC_CRON_TOKEN is weak or not exactly 32 high-entropy characters.",
            "Generate a random 32-character alphanumeric STATIC_CRON_TOKEN.",
        )

    # 8. ALLOW_WEBHOOKS=true SSRF exposure notice
    if env.get("ALLOW_WEBHOOKS", "false").strip().lower() in {"true", "1", "yes"}:
        add(
            "FF3-008", "MEDIUM", "ALLOW_WEBHOOKS",
            "ALLOW_WEBHOOKS=true enables outbound HTTP requests from the server (SSRF risk if egress is unrestricted).",
            "Disable ALLOW_WEBHOOKS unless needed, or enforce egress firewall rules blocking RFC1918/metadata IPs.",
        )

    # 9. AUTHENTICATION_GUARD=remote_user_guard without header or trusted proxy restriction
    guard = env.get("AUTHENTICATION_GUARD", "web").strip().lower()
    if guard == "remote_user_guard":
        if not env.get("AUTHENTICATION_GUARD_HEADER", "").strip() or tp in {"", "*", "**"}:
            add(
                "FF3-009", "HIGH", "AUTHENTICATION_GUARD_HEADER",
                "remote_user_guard enabled without explicit AUTHENTICATION_GUARD_HEADER or strict TRUSTED_PROXIES.",
                "Set AUTHENTICATION_GUARD_HEADER and lock down TRUSTED_PROXIES to your reverse proxy IP/CIDR.",
            )

    # 10. ENABLE_EXTERNAL_MAP=true privacy leak
    if env.get("ENABLE_EXTERNAL_MAP", "false").strip().lower() in {"true", "1", "yes"}:
        add(
            "FF3-010", "LOW", "ENABLE_EXTERNAL_MAP",
            "ENABLE_EXTERNAL_MAP=true sends transaction coordinates to external map tile servers.",
            "Set ENABLE_EXTERNAL_MAP=false to keep financial location data strictly local.",
        )

    return findings


def summarize(findings: list[dict]) -> dict:
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - counts["CRITICAL"] * 30 - counts["HIGH"] * 18 - counts["MEDIUM"] * 10 - counts["LOW"] * 4)
    return {"score": score, "counts": counts, "total_findings": len(findings), "findings": findings}


def run_self_test() -> None:
    insecure_env = """
    export APP_DEBUG=true # left on
    APP_KEY="SomeRandomStringOf32CharsExactly"
    TRUSTED_PROXIES=*
    APP_URL=http://finance.example.com
    COOKIE_SECURE=false
    DB_CONNECTION=mysql
    DB_PASSWORD=firefly
    STATIC_CRON_TOKEN=12345
    ALLOW_WEBHOOKS=true
    AUTHENTICATION_GUARD=remote_user_guard
    ENABLE_EXTERNAL_MAP=true
    """
    res_bad = summarize(audit_firefly_env(parse_dotenv(insecure_env)))
    rule_ids = {f["rule_id"] for f in res_bad["findings"]}
    expected = {f"FF3-0{i:02d}" for i in range(1, 11)}
    assert expected.issubset(rule_ids), f"Missing rules: {expected - rule_ids}"
    assert res_bad["score"] == 0, f"Expected score 0, got {res_bad['score']}"

    secure_env = """
    APP_DEBUG=false
    APP_KEY="a9X!kP2mQ7#vL4nR8zT1wB6yC3dF5gH0"
    TRUSTED_PROXIES=172.18.0.2
    APP_URL=https://finance.internal.example
    COOKIE_SECURE=true
    DB_CONNECTION=pgsql
    DB_PASSWORD="Super$trongPgPass987654!#"
    STATIC_CRON_TOKEN="k8M2pQ9xL4vN7bR1cT6wY3zA5dF0gH2j"
    ALLOW_WEBHOOKS=false
    AUTHENTICATION_GUARD=web
    ENABLE_EXTERNAL_MAP=false
    """
    res_ok = summarize(audit_firefly_env(parse_dotenv(secure_env)))
    assert res_ok["total_findings"] == 0 and res_ok["score"] == 100, f"Unexpected findings: {res_ok}"

    # Edge case: escaped quotes & malformed URL
    edge_env = 'APP_URL="http://[::1:invalid"\nAPP_KEY="a9X!kP2mQ7#vL4nR8zT1wB6yC3dF5gH0"\nDB_CONNECTION=sqlite\n'
    res_edge = summarize(audit_firefly_env(parse_dotenv(edge_env)))
    assert any(f["rule_id"] == "FF3-004" for f in res_edge["findings"])
    print(f"FIREFLY3 SELF-TEST PASS: insecure_findings={res_bad['total_findings']} (score={res_bad['score']}), secure_findings={res_ok['total_findings']} (score={res_ok['score']})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Firefly III .env Security Auditor")
    parser.add_argument("env_file", nargs="?", help="Path to Firefly III .env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.env_file:
        parser.error("Provide an .env file path or --self-test")

    try:
        text = Path(args.env_file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading {args.env_file}: {exc}", file=sys.stderr)
        return 1
    report = summarize(audit_firefly_env(parse_dotenv(text)))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Firefly III Security Score: {report['score']}/100 ({report['total_findings']} findings)")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
    return 2 if report["counts"]["CRITICAL"] or report["counts"]["HIGH"] else 0


if __name__ == "__main__":
    sys.exit(main())
