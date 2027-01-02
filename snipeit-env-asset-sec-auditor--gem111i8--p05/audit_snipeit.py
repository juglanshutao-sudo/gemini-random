#!/usr/bin/env python3
"""Snipe-IT .env Asset Management Security Auditor (P05 / gem111i8).

Audits Snipe-IT Laravel .env files for production security misconfigurations:
- APP_DEBUG enabled
- Missing, placeholder, or weak APP_KEY
- Non-HTTPS APP_URL on non-loopback hosts
- Insecure session cookie flags (SESSION_SECURE_COOKIE)
- Weak or default DB_PASSWORD
- Unencrypted SMTP transport (MAIL_ENCRYPTION)
- Clickjacking exposure (ALLOW_IFRAMING=true)
- Non-production APP_ENV or DEBUGBAR_ENABLED=true
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse


WEAK_SECRETS = {
    "",
    "secret",
    "password",
    "changeme",
    "your_password",
    "your_db_password",
    "snipeit",
    "admin",
    "root",
    "123456",
    "12345678",
    "qwerty",
    "change_me",
    "some_random_string",
    "base64:changeme",
}

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    line: int
    message: str
    remediation: str


def _strip_inline_comment_and_quotes(raw_val: str) -> str:
    """Parse .env value supporting single/double quotes, escapes, and inline # comments."""
    val = raw_val.strip()
    if not val:
        return ""
    if val[0] in ("'", '"'):
        quote = val[0]
        out: List[str] = []
        i = 1
        while i < len(val):
            ch = val[i]
            if ch == "\\" and quote == '"' and i + 1 < len(val):
                nxt = val[i + 1]
                escape_map = {"n": "\n", "r": "\r", "t": "\t", '"': '"', "\\": "\\"}
                out.append(escape_map.get(nxt, nxt))
                i += 2
                continue
            if ch == quote:
                return "".join(out)
            out.append(ch)
            i += 1
        return "".join(out)
    # Unquoted value: strip inline comment preceded by whitespace
    m = re.search(r"\s+#", val)
    if m:
        val = val[: m.start()].rstrip()
    return val


def parse_env_text(text: str) -> Tuple[Dict[str, Tuple[str, int]], List[Finding]]:
    """Parse .env content into {KEY: (value, line_no)} and syntax findings."""
    env: Dict[str, Tuple[str, int]] = {}
    findings: List[Finding] = []
    for idx, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            findings.append(
                Finding(
                    rule_id="SNIPE000",
                    severity="LOW",
                    key="(syntax)",
                    line=idx,
                    message=f"Malformed .env entry without '=': {raw_line.strip()[:60]}",
                    remediation="Remove or fix malformed line to follow KEY=VALUE format.",
                )
            )
            continue
        key_part, val_part = line.split("=", 1)
        key = key_part.strip()
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key):
            findings.append(
                Finding(
                    rule_id="SNIPE000",
                    severity="LOW",
                    key=key or "(empty)",
                    line=idx,
                    message=f"Invalid environment variable name '{key}'.",
                    remediation="Use standard uppercase alphanumeric + underscore variable names.",
                )
            )
            continue
        env[key] = (_strip_inline_comment_and_quotes(val_part), idx)
    return env, findings


def _is_truthy(val: str) -> bool:
    return val.strip().lower() in {"true", "1", "yes", "on"}


def _is_falsy(val: str) -> bool:
    return val.strip().lower() in {"false", "0", "no", "off"}


def _validate_app_key(val: str) -> Tuple[bool, str]:
    v = val.strip()
    if not v or v.lower() in WEAK_SECRETS or "changeme" in v.lower():
        return False, "APP_KEY is empty or uses a known placeholder."
    if v.startswith("base64:"):
        b64 = v[len("base64:") :]
        try:
            decoded = base64.b64decode(b64, validate=True)
        except Exception:
            return False, "APP_KEY has 'base64:' prefix but is not valid base64."
        if len(decoded) < 32:
            return False, f"Decoded APP_KEY is only {len(decoded)} bytes (AES-256-CBC requires 32 bytes)."
        if len(set(decoded)) < 8:
            return False, "Decoded APP_KEY has dangerously low entropy."
        return True, ""
    if len(v) < 32:
        return False, f"Raw APP_KEY is only {len(v)} chars (minimum 32 chars required)."
    if len(set(v)) < 8:
        return False, "Raw APP_KEY has dangerously low entropy."
    return True, ""


def audit_snipeit_env(text: str) -> Dict[str, object]:
    env, findings = parse_env_text(text)

    # SNIPE001: APP_DEBUG
    if "APP_DEBUG" in env:
        val, ln = env["APP_DEBUG"]
        if _is_truthy(val):
            findings.append(
                Finding(
                    rule_id="SNIPE001",
                    severity="CRITICAL",
                    key="APP_DEBUG",
                    line=ln,
                    message="APP_DEBUG is enabled; stack traces and secret env variables may leak on errors.",
                    remediation="Set APP_DEBUG=false in production.",
                )
            )

    # SNIPE002: APP_KEY
    if "APP_KEY" not in env:
        findings.append(
            Finding(
                rule_id="SNIPE002",
                severity="CRITICAL",
                key="APP_KEY",
                line=0,
                message="APP_KEY is missing; Laravel encryption and session signing cannot operate securely.",
                remediation="Generate a 32-byte key via 'php artisan key:generate'.",
            )
        )
    else:
        val, ln = env["APP_KEY"]
        ok, reason = _validate_app_key(val)
        if not ok:
            findings.append(
                Finding(
                    rule_id="SNIPE002",
                    severity="CRITICAL",
                    key="APP_KEY",
                    line=ln,
                    message=reason,
                    remediation="Regenerate with 'php artisan key:generate' (base64-encoded 32 random bytes).",
                )
            )

    # SNIPE003: APP_URL HTTPS check
    app_url_is_https = False
    if "APP_URL" in env:
        val, ln = env["APP_URL"]
        try:
            parsed = urlparse(val)
        except ValueError:
            findings.append(
                Finding(
                    rule_id="SNIPE003",
                    severity="HIGH",
                    key="APP_URL",
                    line=ln,
                    message=f"APP_URL '{val}' is not a valid URL.",
                    remediation="Set APP_URL to a valid https:// origin.",
                )
            )
            parsed = None
        if parsed is not None:
            scheme = (parsed.scheme or "").lower()
            host = (parsed.hostname or "").lower()
            if scheme == "https":
                app_url_is_https = True
            elif scheme == "http" and host not in LOOPBACK_HOSTS:
                findings.append(
                    Finding(
                        rule_id="SNIPE003",
                        severity="HIGH",
                        key="APP_URL",
                        line=ln,
                        message=f"APP_URL uses plaintext HTTP on non-loopback host '{host or val}'.",
                        remediation="Serve Snipe-IT over HTTPS and set APP_URL=https://<domain>.",
                    )
                )
            elif scheme not in {"http", "https"}:
                findings.append(
                    Finding(
                        rule_id="SNIPE003",
                        severity="MEDIUM",
                        key="APP_URL",
                        line=ln,
                        message=f"APP_URL has unexpected scheme '{scheme or '(none)'}'.",
                        remediation="Set APP_URL to an https:// URL.",
                    )
                )

    # SNIPE004: SESSION_SECURE_COOKIE
    if "SESSION_SECURE_COOKIE" in env:
        val, ln = env["SESSION_SECURE_COOKIE"]
        if _is_falsy(val):
            findings.append(
                Finding(
                    rule_id="SNIPE004",
                    severity="HIGH",
                    key="SESSION_SECURE_COOKIE",
                    line=ln,
                    message="SESSION_SECURE_COOKIE is disabled; session cookies may be sent over HTTP.",
                    remediation="Set SESSION_SECURE_COOKIE=true when running behind HTTPS.",
                )
            )
    elif app_url_is_https:
        findings.append(
            Finding(
                rule_id="SNIPE004",
                severity="MEDIUM",
                key="SESSION_SECURE_COOKIE",
                line=0,
                message="APP_URL is HTTPS but SESSION_SECURE_COOKIE is not explicitly set to true.",
                remediation="Add SESSION_SECURE_COOKIE=true to enforce Secure flag on session cookies.",
            )
        )

    # SNIPE005: DB_PASSWORD
    if "DB_PASSWORD" not in env:
        findings.append(
            Finding(
                rule_id="SNIPE005",
                severity="HIGH",
                key="DB_PASSWORD",
                line=0,
                message="DB_PASSWORD is not defined.",
                remediation="Set a strong unique DB_PASSWORD (16+ random characters).",
            )
        )
    else:
        val, ln = env["DB_PASSWORD"]
        if val.strip().lower() in WEAK_SECRETS or len(val.strip()) < 12:
            findings.append(
                Finding(
                    rule_id="SNIPE005",
                    severity="HIGH",
                    key="DB_PASSWORD",
                    line=ln,
                    message="DB_PASSWORD is empty, weak, or shorter than 12 characters.",
                    remediation="Rotate DB_PASSWORD to a random secret with at least 16 characters.",
                )
            )

    # SNIPE006: MAIL_ENCRYPTION
    mail_host = env.get("MAIL_HOST", ("", 0))[0].strip().lower().strip("[]")
    if mail_host and mail_host not in LOOPBACK_HOSTS:
        if "MAIL_ENCRYPTION" not in env:
            findings.append(
                Finding(
                    rule_id="SNIPE006",
                    severity="MEDIUM",
                    key="MAIL_ENCRYPTION",
                    line=0,
                    message=f"Remote MAIL_HOST '{mail_host}' configured without MAIL_ENCRYPTION.",
                    remediation="Set MAIL_ENCRYPTION=tls or ssl.",
                )
            )
        else:
            val, ln = env["MAIL_ENCRYPTION"]
            if val.strip().lower() in {"", "null", "none", "false"}:
                findings.append(
                    Finding(
                        rule_id="SNIPE006",
                        severity="MEDIUM",
                        key="MAIL_ENCRYPTION",
                        line=ln,
                        message=f"MAIL_ENCRYPTION is '{val}' for remote SMTP host '{mail_host}'.",
                        remediation="Enable TLS via MAIL_ENCRYPTION=tls.",
                    )
                )

    # SNIPE007: ALLOW_IFRAMING
    if "ALLOW_IFRAMING" in env:
        val, ln = env["ALLOW_IFRAMING"]
        if _is_truthy(val):
            findings.append(
                Finding(
                    rule_id="SNIPE007",
                    severity="MEDIUM",
                    key="ALLOW_IFRAMING",
                    line=ln,
                    message="ALLOW_IFRAMING=true weakens clickjacking protections (X-Frame-Options / CSP).",
                    remediation="Set ALLOW_IFRAMING=false unless framing is strictly required.",
                )
            )

    # SNIPE008: APP_ENV / DEBUGBAR_ENABLED
    if "APP_ENV" in env:
        val, ln = env["APP_ENV"]
        if val.strip().lower() != "production":
            findings.append(
                Finding(
                    rule_id="SNIPE008",
                    severity="MEDIUM",
                    key="APP_ENV",
                    line=ln,
                    message=f"APP_ENV is '{val}' instead of 'production'.",
                    remediation="Set APP_ENV=production on production deployments.",
                )
            )
    if "DEBUGBAR_ENABLED" in env:
        val, ln = env["DEBUGBAR_ENABLED"]
        if _is_truthy(val):
            findings.append(
                Finding(
                    rule_id="SNIPE008",
                    severity="HIGH",
                    key="DEBUGBAR_ENABLED",
                    line=ln,
                    message="DEBUGBAR_ENABLED=true exposes SQL queries, routes, and request metadata.",
                    remediation="Set DEBUGBAR_ENABLED=false.",
                )
            )

    severity_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    findings.sort(key=lambda f: (severity_order.get(f.severity, 9), f.line, f.rule_id))
    counts = {sev: sum(1 for f in findings if f.severity == sev) for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    score = max(0, 100 - counts["CRITICAL"] * 30 - counts["HIGH"] * 18 - counts["MEDIUM"] * 10 - counts["LOW"] * 3)
    return {
        "auditor": "snipeit-env-asset-sec-auditor",
        "keys_parsed": len(env),
        "security_score": score,
        "severity_counts": counts,
        "passed": counts["CRITICAL"] == 0 and counts["HIGH"] == 0,
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> None:
    good_key = "base64:" + base64.b64encode(bytes(range(32))).decode("ascii")
    secure_env = f"""
# Production Snipe-IT config
export APP_ENV=production
APP_DEBUG=false # disabled in prod
APP_KEY="{good_key}"
APP_URL=https://assets.example.org
SESSION_SECURE_COOKIE=true
DB_PASSWORD="Str0ng#AssetDB!Password2027"
MAIL_HOST=smtp.example.org
MAIL_ENCRYPTION=tls
ALLOW_IFRAMING=false
DEBUGBAR_ENABLED=false
"""
    res_ok = audit_snipeit_env(secure_env)
    assert res_ok["passed"] is True, f"Expected pass, got {res_ok}"
    assert res_ok["security_score"] == 100, f"Expected 100, got {res_ok['security_score']}"
    assert len(res_ok["findings"]) == 0

    insecure_env = """
APP_ENV=local
APP_DEBUG=true
APP_KEY=base64:changeme
APP_URL=http://assets.corp.internal
SESSION_SECURE_COOKIE=false
DB_PASSWORD=secret
MAIL_HOST=smtp.corp.internal
MAIL_ENCRYPTION=null
ALLOW_IFRAMING=true
DEBUGBAR_ENABLED=true
MALFORMED_LINE_NO_EQUALS
"""
    res_bad = audit_snipeit_env(insecure_env)
    ids = {f["rule_id"] for f in res_bad["findings"]}
    for expected in ("SNIPE000", "SNIPE001", "SNIPE002", "SNIPE003", "SNIPE004", "SNIPE005", "SNIPE006", "SNIPE007", "SNIPE008"):
        assert expected in ids, f"Missing expected rule {expected} in {ids}"
    assert res_bad["passed"] is False

    # Edge case: malformed IPv6 URL & escaped quotes
    edge_env = f'APP_KEY="{good_key}"\nAPP_URL="http://[::1:bad"\nDB_PASSWORD="abc\\"def#123456789"\n'
    res_edge = audit_snipeit_env(edge_env)
    assert any(f["rule_id"] == "SNIPE003" for f in res_edge["findings"])
    assert not any(f["rule_id"] == "SNIPE005" for f in res_edge["findings"])

    print(
        json.dumps(
            {
                "self_test": "PASS",
                "secure_score": res_ok["security_score"],
                "insecure_findings": len(res_bad["findings"]),
                "edge_findings": len(res_edge["findings"]),
            },
            indent=2,
        )
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Snipe-IT .env files for security misconfigurations.")
    parser.add_argument("env_file", nargs="?", help="Path to Snipe-IT .env file")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON report")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any finding exists")
    parser.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = parser.parse_args(argv)

    if args.self_test:
        run_self_test()
        return 0
    if not args.env_file:
        parser.error("Provide an env_file path or --self-test.")

    text = Path(args.env_file).read_text(encoding="utf-8")
    report = audit_snipeit_env(text)
    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Snipe-IT .env Security Score: {report['security_score']}/100 ({len(report['findings'])} findings)")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}) {f['key']}: {f['message']}")
    if args.strict and report["findings"]:
        return 2
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
