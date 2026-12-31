#!/usr/bin/env python3
"""PhotoPrism .env / Compose Environment Security Auditor."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import urlparse

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}
WEAK_SECRETS = {
    "", "insecure", "admin", "password", "photoprism", "changeme",
    "secret", "123456", "12345678", "root", "mariadb", "mysql",
}


def strip_inline_comment(val: str) -> str:
    val = val.strip()
    if not val:
        return ""
    if val[0] in ("'", '"'):
        quote = val[0]
        out = []
        i = 1
        while i < len(val):
            ch = val[i]
            if ch == "\\" and quote == '"' and i + 1 < len(val):
                out.append(val[i + 1])
                i += 2
                continue
            if ch == quote:
                return "".join(out)
            out.append(ch)
            i += 1
        return "".join(out)
    m = re.search(r"(?:^|\s)#", val)
    if m:
        val = val[: m.start()]
    return val.strip()


def parse_env_text(text: str) -> Dict[str, Tuple[int, str]]:
    env: Dict[str, Tuple[int, str]] = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("- "):
            line = line[2:].strip()
        line = re.sub(r"^export\s+", "", line)
        if "=" in line:
            k, v = line.split("=", 1)
        elif ":" in line and re.match(r"^[A-Z][A-Z0-9_]*\s*:", line):
            k, v = line.split(":", 1)
        else:
            continue
        key = k.strip().strip('"').strip("'")
        if not re.match(r"^[A-Z][A-Z0-9_]*$", key):
            continue
        env[key] = (lineno, strip_inline_comment(v))
    return env


def is_true(val: str) -> bool:
    return val.strip().lower() in {"1", "true", "yes", "on"}


def safe_urlparse(url: str):
    try:
        return urlparse(url)
    except ValueError:
        return None


def is_loopback_url(url_str: str) -> bool:
    try:
        parsed = urlparse(url_str)
        host = (parsed.hostname or "").lower()
        return host in LOOPBACK_HOSTS
    except Exception:
        return False


def audit_config(text: str) -> List[Dict[str, object]]:
    env = parse_env_text(text)
    findings: List[Dict[str, object]] = []

    def add(rule_id: str, severity: str, key: str, line: int, message: str, remediation: str) -> None:
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "key": key,
            "line": line,
            "message": message,
            "remediation": remediation,
        })

    if "PHOTOPRISM_ADMIN_PASSWORD" in env:
        ln, pw = env["PHOTOPRISM_ADMIN_PASSWORD"]
        if pw.lower() in WEAK_SECRETS or len(pw) < 12:
            add(
                "PP-001", "CRITICAL", "PHOTOPRISM_ADMIN_PASSWORD", ln,
                f"Admin password is weak or default (length={len(pw)}).",
                "Set PHOTOPRISM_ADMIN_PASSWORD to a random secret with >= 16 characters.",
            )
    else:
        add(
            "PP-001", "HIGH", "PHOTOPRISM_ADMIN_PASSWORD", 0,
            "PHOTOPRISM_ADMIN_PASSWORD is not explicitly configured.",
            "Set a strong initial PHOTOPRISM_ADMIN_PASSWORD (>= 16 chars).",
        )

    if "PHOTOPRISM_PUBLIC" in env and is_true(env["PHOTOPRISM_PUBLIC"][1]):
        ln = env["PHOTOPRISM_PUBLIC"][0]
        add(
            "PP-002", "CRITICAL", "PHOTOPRISM_PUBLIC", ln,
            "PHOTOPRISM_PUBLIC=true exposes the entire photo library without authentication.",
            "Set PHOTOPRISM_PUBLIC=false and use explicit share links instead.",
        )

    if "PHOTOPRISM_AUTH_MODE" in env and env["PHOTOPRISM_AUTH_MODE"][1].lower() == "public":
        ln = env["PHOTOPRISM_AUTH_MODE"][0]
        add(
            "PP-003", "CRITICAL", "PHOTOPRISM_AUTH_MODE", ln,
            "PHOTOPRISM_AUTH_MODE=public disables login authentication.",
            "Set PHOTOPRISM_AUTH_MODE=password (or oidc/proxy with trusted reverse proxy).",
        )

    site_url = env.get("PHOTOPRISM_SITE_URL", (0, ""))
    if site_url[1]:
        parsed = safe_urlparse(site_url[1])
        if parsed and parsed.scheme.lower() == "http" and not is_loopback_url(site_url[1]):
            add(
                "PP-004", "HIGH", "PHOTOPRISM_SITE_URL", site_url[0],
                f"Non-loopback site URL uses plaintext HTTP ({parsed.hostname}).",
                "Use https:// in PHOTOPRISM_SITE_URL behind TLS termination.",
            )

    if "PHOTOPRISM_DISABLE_TLS" in env and is_true(env["PHOTOPRISM_DISABLE_TLS"][1]):
        parsed_tls = safe_urlparse(site_url[1]) if site_url[1] else None
        if parsed_tls and not is_loopback_url(site_url[1]) and parsed_tls.scheme.lower() == "http":
            add(
                "PP-005", "HIGH", "PHOTOPRISM_DISABLE_TLS", env["PHOTOPRISM_DISABLE_TLS"][0],
                "TLS is disabled while PHOTOPRISM_SITE_URL serves plaintext HTTP on a non-loopback host.",
                "Enable TLS directly or terminate HTTPS at a reverse proxy and set https:// SITE_URL.",
            )

    db_driver = env.get("PHOTOPRISM_DATABASE_DRIVER", (0, "sqlite"))[1].lower()
    if "PHOTOPRISM_DATABASE_PASSWORD" in env:
        ln, dbpw = env["PHOTOPRISM_DATABASE_PASSWORD"]
        if dbpw.lower() in WEAK_SECRETS or len(dbpw) < 12:
            add(
                "PP-006", "HIGH", "PHOTOPRISM_DATABASE_PASSWORD", ln,
                f"Database password is weak or default (length={len(dbpw)}).",
                "Set PHOTOPRISM_DATABASE_PASSWORD to a random secret with >= 16 characters.",
            )
    elif db_driver in {"mysql", "mariadb"}:
        add(
            "PP-006", "HIGH", "PHOTOPRISM_DATABASE_PASSWORD", 0,
            f"Database driver '{db_driver}' configured without PHOTOPRISM_DATABASE_PASSWORD.",
            "Set a strong PHOTOPRISM_DATABASE_PASSWORD.",
        )

    if "PHOTOPRISM_DEBUG" in env and is_true(env["PHOTOPRISM_DEBUG"][1]):
        add(
            "PP-007", "MEDIUM", "PHOTOPRISM_DEBUG", env["PHOTOPRISM_DEBUG"][0],
            "PHOTOPRISM_DEBUG=true enables verbose diagnostics that can leak paths and tokens.",
            "Set PHOTOPRISM_DEBUG=false in production.",
        )

    if "PHOTOPRISM_HTTP_HOST" in env:
        ln, host = env["PHOTOPRISM_HTTP_HOST"]
        parsed_http = safe_urlparse(site_url[1]) if site_url[1] else None
        if host in {"0.0.0.0", "::"} and (not parsed_http or parsed_http.scheme.lower() != "https"):
            add(
                "PP-008", "MEDIUM", "PHOTOPRISM_HTTP_HOST", ln,
                f"HTTP listener bound to wildcard {host} without an https:// SITE_URL.",
                "Bind to 127.0.0.1 behind a TLS reverse proxy or configure HTTPS.",
            )

    return findings


def run_self_test() -> None:
    insecure_sample = """
    # Demo insecure PhotoPrism .env
    export PHOTOPRISM_ADMIN_PASSWORD="insecure" # default from compose
    PHOTOPRISM_PUBLIC=true
    PHOTOPRISM_AUTH_MODE=public
    PHOTOPRISM_SITE_URL="http://photos.example.com:2342/"
    PHOTOPRISM_DISABLE_TLS=true
    PHOTOPRISM_DATABASE_DRIVER=mysql
    PHOTOPRISM_DATABASE_PASSWORD=photoprism
    PHOTOPRISM_DEBUG=true
    PHOTOPRISM_HTTP_HOST=0.0.0.0
    """
    bad = audit_config(insecure_sample)
    bad_ids = {f["rule_id"] for f in bad}
    expected = {"PP-001", "PP-002", "PP-003", "PP-004", "PP-005", "PP-006", "PP-007", "PP-008"}
    assert expected.issubset(bad_ids), f"Missing rules: {expected - bad_ids}"

    secure_sample = """
    export PHOTOPRISM_ADMIN_PASSWORD="k9#V2!mQ7$xL4@pZ8&nR" # strong secret with # inside quotes
    PHOTOPRISM_PUBLIC=false
    PHOTOPRISM_AUTH_MODE=password
    PHOTOPRISM_SITE_URL="https://photos.example.com/"
    PHOTOPRISM_DISABLE_TLS=true
    PHOTOPRISM_DATABASE_DRIVER=mysql
    PHOTOPRISM_DATABASE_PASSWORD="t4!B8^wK2*jM9%cF5@qH"
    PHOTOPRISM_DEBUG=false
    PHOTOPRISM_HTTP_HOST=127.0.0.1
    """
    good = audit_config(secure_sample)
    assert good == [], f"Expected 0 findings on secure sample, got: {good}"

    loopback_sample = """
    PHOTOPRISM_ADMIN_PASSWORD="k9#V2!mQ7$xL4@pZ8&nR"
    PHOTOPRISM_SITE_URL="http://localhost:2342/"
    PHOTOPRISM_DISABLE_TLS=true
    """
    lb = audit_config(loopback_sample)
    assert lb == [], f"Loopback HTTP should not trigger TLS findings, got: {lb}"
    print(f"PHOTOPRISM SELF-TEST PASS: insecure_findings={len(bad)}, secure_findings=0, loopback_findings=0")


def main() -> int:
    parser = argparse.ArgumentParser(description="PhotoPrism .env Security Auditor")
    parser.add_argument("file", nargs="?", help="Path to PhotoPrism .env or compose env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.file:
        parser.error("Provide a file path or --self-test")
    text = Path(args.file).read_text(encoding="utf-8")
    findings = audit_config(text)
    if args.json:
        print(json.dumps({"file": args.file, "count": len(findings), "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}) {f['key']}: {f['message']}")
        if not findings:
            print("PASS: 0 security findings.")
    has_blocking = any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings)
    return 1 if has_blocking else 0


if __name__ == "__main__":
    sys.exit(main())
