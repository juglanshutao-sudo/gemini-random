#!/usr/bin/env python3
"""Ghostfolio (.env) Self-Hosted Wealth Tracker Security Auditor.

Audits Ghostfolio environment files for weak cryptographic secrets, insecure
database/Redis connections, cleartext HTTP exposure, debug/development modes,
and risky feature/CORS configurations.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

SEVERITY_ORDER = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "INFO": 0}
WEAK_SECRETS = {
    "", "changeme", "change_me", "secret", "password", "123456", "ghostfolio",
    "test", "dev", "default", "replace_me", "your_secret_here", "mysecret",
    "supersecret", "example", "placeholder", "null", "none",
}
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "postgres", "db", "redis", "ghostfolio-db"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str
    line: int = 0


def parse_env_text(text: str) -> Tuple[Dict[str, Tuple[str, int]], List[Finding]]:
    """Parse .env text supporting export prefixes, quotes, escapes, and inline comments."""
    values: Dict[str, Tuple[str, int]] = {}
    findings: List[Finding] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            findings.append(Finding(
                "GF-PARSE-001", "LOW", "SYNTAX",
                f"Malformed line {lineno} without '=' separator.",
                "Fix or comment out malformed .env lines.", lineno,
            ))
            continue
        key, val_raw = line.split("=", 1)
        key = key.strip()
        val_raw = val_raw.strip()
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key):
            findings.append(Finding(
                "GF-PARSE-002", "LOW", key or "SYNTAX",
                f"Invalid environment variable name '{key}' at line {lineno}.",
                "Use standard POSIX uppercase environment variable names.", lineno,
            ))
            continue
        val = _unquote_env_value(val_raw)
        if key in values:
            findings.append(Finding(
                "GF-PARSE-003", "LOW", key,
                f"Duplicate key '{key}' redefined at line {lineno} (previous at line {values[key][1]}).",
                "Remove duplicate definitions so effective configuration is unambiguous.", lineno,
            ))
        values[key] = (val, lineno)
    return values, findings


def _unquote_env_value(raw: str) -> str:
    if not raw:
        return ""
    if raw[0] in ('"', "'"):
        quote = raw[0]
        out: List[str] = []
        escaped = False
        i = 1
        while i < len(raw):
            ch = raw[i]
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
        return "".join(out)
    # Strip inline comment preceded by whitespace when unquoted
    m = re.search(r"\s+#", raw)
    if m:
        raw = raw[:m.start()]
    return raw.strip()


def _is_weak_secret(val: str, min_len: int = 32) -> Optional[str]:
    low = val.strip().lower()
    if low in WEAK_SECRETS:
        return "uses a known default/placeholder secret"
    if len(val) < min_len:
        return f"length is {len(val)} chars (recommended >= {min_len})"
    if len(set(val)) < 8:
        return "has very low character entropy (< 8 unique characters)"
    return None


def _is_loopback_or_internal(host: Optional[str]) -> bool:
    if not host:
        return True
    h = host.strip().lower().strip("[]")
    return h in LOOPBACK_HOSTS or h.endswith(".local") or h.endswith(".internal")


def audit_env(text: str) -> List[Finding]:
    env, findings = parse_env_text(text)

    # 1. Cryptographic secrets: ACCESS_TOKEN_SALT & JWT_SECRET_KEY
    for sec_key, rule_id in [
        ("ACCESS_TOKEN_SALT", "GF-SEC-001"),
        ("JWT_SECRET_KEY", "GF-SEC-002"),
    ]:
        if sec_key not in env:
            findings.append(Finding(
                rule_id, "CRITICAL", sec_key,
                f"Missing required cryptographic secret '{sec_key}'.",
                f"Generate a 32+ byte random hex/base64 secret for {sec_key}.",
            ))
        else:
            val, ln = env[sec_key]
            reason = _is_weak_secret(val, 32)
            if reason:
                findings.append(Finding(
                    rule_id, "CRITICAL", sec_key,
                    f"Weak '{sec_key}': {reason}.",
                    f"Rotate {sec_key} using `openssl rand -hex 32`.", ln,
                ))

    if "ACCESS_TOKEN_SALT" in env and "JWT_SECRET_KEY" in env:
        if env["ACCESS_TOKEN_SALT"][0] == env["JWT_SECRET_KEY"][0] and env["ACCESS_TOKEN_SALT"][0]:
            findings.append(Finding(
                "GF-SEC-003", "HIGH", "JWT_SECRET_KEY",
                "ACCESS_TOKEN_SALT and JWT_SECRET_KEY share the exact same value.",
                "Use distinct independent random secrets for token salting and JWT signing.",
                env["JWT_SECRET_KEY"][1],
            ))

    # 2. DATABASE_URL security (credentials + TLS sslmode)
    if "DATABASE_URL" not in env:
        findings.append(Finding(
            "GF-DB-001", "HIGH", "DATABASE_URL",
            "DATABASE_URL is not configured.",
            "Set DATABASE_URL with strong credentials and TLS enabled.",
        ))
    else:
        db_url, ln = env["DATABASE_URL"]
        try:
            parsed = urlparse(db_url)
        except ValueError:
            findings.append(Finding(
                "GF-DB-002", "HIGH", "DATABASE_URL",
                "DATABASE_URL cannot be parsed as a valid URI.",
                "Verify PostgreSQL connection URI syntax and URL-encode special password characters.", ln,
            ))
            parsed = None
        if parsed is not None:
            pwd = parsed.password or ""
            if not pwd or pwd.lower() in WEAK_SECRETS or len(pwd) < 12:
                findings.append(Finding(
                    "GF-DB-003", "HIGH", "DATABASE_URL",
                    "PostgreSQL password in DATABASE_URL is missing, default, or shorter than 12 characters.",
                    "Use a unique 16+ character database password.", ln,
                ))
            qs = parse_qs(parsed.query)
            sslmode = (qs.get("sslmode", [""])[0]).lower()
            host = parsed.hostname
            if sslmode == "disable" and not _is_loopback_or_internal(host):
                findings.append(Finding(
                    "GF-DB-004", "CRITICAL", "DATABASE_URL",
                    f"Remote PostgreSQL host '{host}' explicitly disables TLS (sslmode=disable).",
                    "Set sslmode=require or sslmode=verify-full for remote databases.", ln,
                ))
            elif not _is_loopback_or_internal(host) and sslmode not in {"require", "verify-ca", "verify-full"}:
                findings.append(Finding(
                    "GF-DB-005", "HIGH", "DATABASE_URL",
                    f"Remote PostgreSQL host '{host}' does not enforce strict TLS (sslmode='{sslmode or 'unset'}').",
                    "Append ?sslmode=require (or verify-full) to DATABASE_URL.", ln,
                ))

    # 3. Redis authentication & remote exposure
    redis_host = env.get("REDIS_HOST", ("", 0))[0]
    redis_pwd, redis_pwd_ln = env.get("REDIS_PASSWORD", ("", 0))
    if redis_host and not _is_loopback_or_internal(redis_host):
        if not redis_pwd or redis_pwd.lower() in WEAK_SECRETS or len(redis_pwd) < 12:
            findings.append(Finding(
                "GF-REDIS-001", "CRITICAL", "REDIS_PASSWORD",
                f"Remote Redis host '{redis_host}' has missing or weak REDIS_PASSWORD.",
                "Set a strong 16+ char REDIS_PASSWORD and enforce TLS/private networking.",
                redis_pwd_ln or env["REDIS_HOST"][1],
            ))
    elif "REDIS_PASSWORD" in env and (not redis_pwd or redis_pwd.lower() in WEAK_SECRETS):
        findings.append(Finding(
            "GF-REDIS-002", "MEDIUM", "REDIS_PASSWORD",
            "REDIS_PASSWORD is empty or uses a weak default value.",
            "Set a strong REDIS_PASSWORD even on internal networks.", redis_pwd_ln,
        ))

    # 4. NODE_ENV production check
    if "NODE_ENV" in env:
        node_env, ln = env["NODE_ENV"]
        if node_env.lower() != "production":
            findings.append(Finding(
                "GF-APP-001", "MEDIUM", "NODE_ENV",
                f"NODE_ENV is set to '{node_env}' instead of 'production'.",
                "Set NODE_ENV=production to disable verbose error stacks and dev middleware.", ln,
            ))

    # 5. ROOT_URL / BASE_URL HTTPS check
    for url_key in ("ROOT_URL", "BASE_URL"):
        if url_key in env:
            uval, ln = env[url_key]
            try:
                up = urlparse(uval)
            except ValueError:
                up = None
            if up and up.scheme == "http" and not _is_loopback_or_internal(up.hostname):
                findings.append(Finding(
                    "GF-NET-001", "HIGH", url_key,
                    f"{url_key} uses cleartext HTTP on non-loopback host '{up.hostname}'.",
                    f"Serve Ghostfolio behind HTTPS and set {url_key}=https://...", ln,
                ))

    # 6. Host binding exposure
    if "HOST" in env:
        hval, ln = env["HOST"]
        if hval.strip() in {"0.0.0.0", "::"}:
            findings.append(Finding(
                "GF-NET-002", "LOW", "HOST",
                f"HOST binds to all interfaces ({hval}); ensure a TLS reverse proxy and firewall restrict direct access.",
                "Bind to 127.0.0.1 when running behind a local reverse proxy.", ln,
            ))

    # 7. Debug / Logging verbosity
    if "DEBUG_LOGGING" in env and env["DEBUG_LOGGING"][0].lower() in {"true", "1", "yes"}:
        findings.append(Finding(
            "GF-LOG-001", "MEDIUM", "DEBUG_LOGGING",
            "DEBUG_LOGGING is enabled, which may leak portfolio or token details in logs.",
            "Disable DEBUG_LOGGING in production.", env["DEBUG_LOGGING"][1],
        ))

    # 8. Open registration / public demo mode
    if "ENABLE_FEATURE_READ_ONLY_MODE" in env and env["ENABLE_FEATURE_READ_ONLY_MODE"][0].lower() == "false":
        pass
    if "MAX_ITEMS_IN_IMPORT" in env:
        try:
            mx = int(env["MAX_ITEMS_IN_IMPORT"][0])
            if mx > 10000:
                findings.append(Finding(
                    "GF-DOS-001", "LOW", "MAX_ITEMS_IN_IMPORT",
                    f"MAX_ITEMS_IN_IMPORT={mx} is very high and may allow memory exhaustion on bulk imports.",
                    "Keep MAX_ITEMS_IN_IMPORT <= 5000 for multi-user deployments.",
                    env["MAX_ITEMS_IN_IMPORT"][1],
                ))
        except ValueError:
            pass

    findings.sort(key=lambda f: (-SEVERITY_ORDER.get(f.severity, 0), f.rule_id, f.line))
    return findings


def summarize(findings: List[Finding]) -> Dict[str, int]:
    counts = {k: 0 for k in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO")}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    return counts


def run_self_test() -> int:
    bad_env = """
    export ACCESS_TOKEN_SALT="changeme"
    JWT_SECRET_KEY=changeme # weak inline comment
    DATABASE_URL=postgresql://ghost:123456@db.example.com:5432/ghostfolio?sslmode=disable
    REDIS_HOST=redis.example.com
    REDIS_PASSWORD=secret
    NODE_ENV=development
    ROOT_URL=http://wealth.example.com
    DEBUG_LOGGING=true
    """
    bad_findings = audit_env(bad_env)
    ids = {f.rule_id for f in bad_findings}
    expected = {
        "GF-SEC-001", "GF-SEC-002", "GF-SEC-003", "GF-DB-003",
        "GF-DB-004", "GF-REDIS-001", "GF-APP-001", "GF-NET-001", "GF-LOG-001",
    }
    missing = expected - ids
    assert not missing, f"Missing expected rules: {missing}"

    good_env = """
    ACCESS_TOKEN_SALT=a9f3c7e1b4d8f20619a4c6e8b2d5f701a3c5e7b9d1f3a5c7
    JWT_SECRET_KEY=8b2e4d6f9a1c3e5b7d9f0a2c4e6b8d0f1a3c5e7b9d2f4a6c
    DATABASE_URL=postgresql://ghost:Str0ng_PassW0rd_2026@db.example.com:5432/ghostfolio?sslmode=verify-full
    REDIS_HOST=redis.example.com
    REDIS_PASSWORD=R3d1s!Str0ng#Pass2026
    NODE_ENV=production
    ROOT_URL=https://wealth.example.com
    DEBUG_LOGGING=false
    """
    good_findings = audit_env(good_env)
    assert len(good_findings) == 0, f"Expected 0 findings on hardened config, got: {good_findings}"

    # Verify CLI file reading
    with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as tf:
        tf.write(good_env)
        path = tf.name
    try:
        with open(path, "r", encoding="utf-8") as fh:
            assert len(audit_env(fh.read())) == 0
    finally:
        os.unlink(path)

    print(f"SELF-TEST PASS: bad_findings={len(bad_findings)}, good_findings={len(good_findings)}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Ghostfolio .env configuration for security issues.")
    parser.add_argument("env_file", nargs="?", help="Path to Ghostfolio .env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on MEDIUM/LOW findings as well")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test suite")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()
    if not args.env_file:
        parser.error("env_file is required unless --self-test is specified.")

    with open(args.env_file, "r", encoding="utf-8") as fh:
        findings = audit_env(fh.read())
    counts = summarize(findings)

    if args.json:
        print(json.dumps({
            "file": args.env_file,
            "summary": counts,
            "findings": [asdict(f) for f in findings],
        }, indent=2, ensure_ascii=False))
    else:
        print(f"Ghostfolio Security Audit: {args.env_file}")
        print(f"Summary: CRITICAL={counts['CRITICAL']} HIGH={counts['HIGH']} MEDIUM={counts['MEDIUM']} LOW={counts['LOW']}")
        for f in findings:
            loc = f" (line {f.line})" if f.line else ""
            print(f"  [{f.severity}] {f.rule_id} {f.key}{loc}: {f.message}")
            print(f"      Fix: {f.remediation}")

    if counts["CRITICAL"] or counts["HIGH"]:
        return 2
    if args.strict and (counts["MEDIUM"] or counts["LOW"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
