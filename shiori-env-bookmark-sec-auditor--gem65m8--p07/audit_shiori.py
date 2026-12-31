#!/usr/bin/env python3
"""Shiori (.env) Self-Hosted Bookmark Manager Security Auditor.

Audits Shiori environment configurations for weak/missing JWT secret keys,
insecure PostgreSQL/MySQL URLs (weak passwords or disabled/missing TLS),
development mode enabled, exposed HTTP bind address, and insecure defaults.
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
    "", "changeme", "secret", "password", "shiori", "123456", "admin",
    "test", "dev", "default", "replace_me", "gopher", "example",
}
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "postgres", "db", "mysql", "mariadb"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str
    line: int = 0


def _unquote(raw: str) -> str:
    if not raw:
        return ""
    if raw[0] in ('"', "'"):
        q = raw[0]
        out: List[str] = []
        esc = False
        for ch in raw[1:]:
            if esc:
                out.append(ch)
                esc = False
            elif ch == "\\" and q == '"':
                esc = True
            elif ch == q:
                break
            else:
                out.append(ch)
        return "".join(out)
    m = re.search(r"\s+#", raw)
    if m:
        raw = raw[:m.start()]
    return raw.strip()


def parse_env_text(text: str) -> Tuple[Dict[str, Tuple[str, int]], List[Finding]]:
    env: Dict[str, Tuple[str, int]] = {}
    findings: List[Finding] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            findings.append(Finding(
                "SH-PARSE-001", "LOW", "SYNTAX",
                f"Malformed line {lineno} without '='.",
                "Fix or comment out malformed .env lines.", lineno,
            ))
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", k):
            findings.append(Finding(
                "SH-PARSE-002", "LOW", k or "SYNTAX",
                f"Invalid variable name '{k}' at line {lineno}.",
                "Use valid POSIX environment variable names.", lineno,
            ))
            continue
        val = _unquote(v.strip())
        if k in env:
            findings.append(Finding(
                "SH-PARSE-003", "LOW", k,
                f"Duplicate key '{k}' at line {lineno} (previous at line {env[k][1]}).",
                "Deduplicate environment variable entries.", lineno,
            ))
        env[k] = (val, lineno)
    return env, findings


def _is_internal(host: Optional[str]) -> bool:
    if not host:
        return True
    h = host.strip().lower().strip("[]")
    return h in LOOPBACK_HOSTS or h.endswith(".local") or h.endswith(".internal")


def audit_env(text: str) -> List[Finding]:
    env, findings = parse_env_text(text)

    # 1. SHIORI_HTTP_SECRET_KEY (session/JWT signing secret)
    if "SHIORI_HTTP_SECRET_KEY" not in env:
        findings.append(Finding(
            "SH-SEC-001", "CRITICAL", "SHIORI_HTTP_SECRET_KEY",
            "SHIORI_HTTP_SECRET_KEY is not set; sessions may rely on ephemeral or predictable keys.",
            "Set SHIORI_HTTP_SECRET_KEY to a 32+ character random value (`openssl rand -hex 32`).",
        ))
    else:
        sec, ln = env["SHIORI_HTTP_SECRET_KEY"]
        if sec.lower() in WEAK_SECRETS or len(sec) < 32 or len(set(sec)) < 8:
            findings.append(Finding(
                "SH-SEC-001", "CRITICAL", "SHIORI_HTTP_SECRET_KEY",
                f"Weak SHIORI_HTTP_SECRET_KEY (len={len(sec)}).",
                "Generate a strong 32+ character secret via `openssl rand -hex 32`.", ln,
            ))

    # 2. SHIORI_DATABASE_URL (Postgres / MySQL / SQLite)
    if "SHIORI_DATABASE_URL" in env:
        db_url, ln = env["SHIORI_DATABASE_URL"]
        if db_url and not db_url.lower().startswith("sqlite"):
            try:
                parsed = urlparse(db_url)
            except ValueError:
                findings.append(Finding(
                    "SH-DB-001", "HIGH", "SHIORI_DATABASE_URL",
                    "SHIORI_DATABASE_URL is not a valid URI.",
                    "Fix URI syntax and URL-encode special characters in passwords.", ln,
                ))
                parsed = None
            if parsed is not None:
                pwd = parsed.password or ""
                if not pwd or pwd.lower() in WEAK_SECRETS or len(pwd) < 12:
                    findings.append(Finding(
                        "SH-DB-002", "HIGH", "SHIORI_DATABASE_URL",
                        "Database password in SHIORI_DATABASE_URL is missing, default, or < 12 characters.",
                        "Use a unique 16+ character database password.", ln,
                    ))
                qs = parse_qs(parsed.query)
                sslmode = (qs.get("sslmode", [""])[0]).lower()
                tls = (qs.get("tls", [""])[0]).lower()
                host = parsed.hostname
                if not _is_internal(host):
                    if sslmode == "disable" or tls == "false":
                        findings.append(Finding(
                            "SH-DB-003", "CRITICAL", "SHIORI_DATABASE_URL",
                            f"Remote database '{host}' explicitly disables TLS.",
                            "Enable TLS (sslmode=require/verify-full for Postgres or tls=true for MySQL).", ln,
                        ))
                    elif sslmode not in {"require", "verify-ca", "verify-full"} and tls not in {"true", "preferred", "custom"}:
                        findings.append(Finding(
                            "SH-DB-004", "HIGH", "SHIORI_DATABASE_URL",
                            f"Remote database '{host}' does not enforce strict TLS.",
                            "Append sslmode=require (Postgres) or tls=true (MySQL) to SHIORI_DATABASE_URL.", ln,
                        ))

    # 3. Development / Debug mode
    if "SHIORI_DEVELOPMENT" in env and env["SHIORI_DEVELOPMENT"][0].lower() in {"true", "1", "yes"}:
        findings.append(Finding(
            "SH-APP-001", "HIGH", "SHIORI_DEVELOPMENT",
            "SHIORI_DEVELOPMENT is enabled in configuration.",
            "Set SHIORI_DEVELOPMENT=false in production.", env["SHIORI_DEVELOPMENT"][1],
        ))

    # 4. Bind address exposure
    if "SHIORI_HTTP_ADDRESS" in env:
        addr, ln = env["SHIORI_HTTP_ADDRESS"]
        if addr.strip() in {"0.0.0.0", "::", ""}:
            findings.append(Finding(
                "SH-NET-001", "MEDIUM", "SHIORI_HTTP_ADDRESS",
                f"SHIORI_HTTP_ADDRESS binds to all interfaces ('{addr or 'default 0.0.0.0'}') over plain HTTP.",
                "Bind to 127.0.0.1 behind a TLS-terminating reverse proxy.", ln,
            ))

    # 5. Root path validation
    if "SHIORI_HTTP_ROOT_PATH" in env:
        rp, ln = env["SHIORI_HTTP_ROOT_PATH"]
        if rp and not rp.startswith("/"):
            findings.append(Finding(
                "SH-APP-002", "LOW", "SHIORI_HTTP_ROOT_PATH",
                f"SHIORI_HTTP_ROOT_PATH='{rp}' does not start with '/'.",
                "Prefix SHIORI_HTTP_ROOT_PATH with '/' (e.g. '/shiori/').", ln,
            ))

    # 6. Storage directory world-accessible / /tmp warning
    if "SHIORI_DIR" in env:
        sdir, ln = env["SHIORI_DIR"]
        norm_dir = sdir.rstrip("/")
        if norm_dir in {"/tmp", "/var/tmp"} or norm_dir.startswith(("/tmp/", "/var/tmp/")):
            findings.append(Finding(
                "SH-FS-001", "HIGH", "SHIORI_DIR",
                f"SHIORI_DIR points to temporary directory '{sdir}' (data loss & multi-user exposure risk).",
                "Store Shiori data in a dedicated persistent directory with 0700 permissions.", ln,
            ))

    # 7. Check for hardcoded default admin password env if operator uses custom bootstrap vars
    for k in ("SHIORI_ADMIN_PASSWORD", "SHIORI_DEFAULT_PASSWORD"):
        if k in env:
            p, ln = env[k]
            if p.lower() in WEAK_SECRETS or len(p) < 12:
                findings.append(Finding(
                    "SH-AUTH-001", "CRITICAL", k,
                    f"Hardcoded weak admin password in {k}.",
                    "Remove default password env vars after bootstrap and rotate to a 16+ char password.", ln,
                ))

    findings.sort(key=lambda f: (-SEVERITY_ORDER.get(f.severity, 0), f.rule_id, f.line))
    return findings


def summarize(findings: List[Finding]) -> Dict[str, int]:
    counts = {k: 0 for k in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO")}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    return counts


def run_self_test() -> int:
    bad_env = """
    export SHIORI_HTTP_SECRET_KEY="shiori"
    SHIORI_DATABASE_URL=postgres://shiori:gopher@db.example.org:5432/shiori?sslmode=disable
    SHIORI_DEVELOPMENT=true
    SHIORI_HTTP_ADDRESS=0.0.0.0
    SHIORI_HTTP_ROOT_PATH=bookmarks
    SHIORI_DIR=/tmp/shiori-data
    SHIORI_ADMIN_PASSWORD=gopher
    """
    bad = audit_env(bad_env)
    ids = {f.rule_id for f in bad}
    expected = {
        "SH-SEC-001", "SH-DB-002", "SH-DB-003", "SH-APP-001",
        "SH-NET-001", "SH-APP-002", "SH-FS-001", "SH-AUTH-001",
    }
    assert not (expected - ids), f"Missing rules: {expected - ids}"

    good_env = """
    SHIORI_HTTP_SECRET_KEY=7f3a9c1e5b2d8f046a2c4e6b8d0f1a3c5e7b9d2f4a6c8e01
    SHIORI_DATABASE_URL=postgres://shiori:Str0ng_Bm_Pass2026@db.example.org:5432/shiori?sslmode=verify-full
    SHIORI_DEVELOPMENT=false
    SHIORI_HTTP_ADDRESS=127.0.0.1
    SHIORI_HTTP_ROOT_PATH=/shiori/
    SHIORI_DIR=/var/lib/shiori
    """
    good = audit_env(good_env)
    assert len(good) == 0, f"Expected 0 findings, got {good}"

    with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as tf:
        tf.write(good_env)
        path = tf.name
    try:
        with open(path, "r", encoding="utf-8") as fh:
            assert len(audit_env(fh.read())) == 0
    finally:
        os.unlink(path)

    print(f"SELF-TEST PASS: bad_findings={len(bad)}, good_findings={len(good)}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Shiori .env configuration for security issues.")
    parser.add_argument("env_file", nargs="?", help="Path to Shiori .env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on MEDIUM/LOW findings")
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
        print(f"Shiori Security Audit: {args.env_file}")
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
