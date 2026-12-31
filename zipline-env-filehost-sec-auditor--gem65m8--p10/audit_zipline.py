#!/usr/bin/env python3
"""Zipline (.env) Self-Hosted File/ShareX Server Security Auditor.

Audits Zipline environment configurations for weak CORE_SECRET, disabled HTTPS
links, open user registration, insecure PostgreSQL DATABASE_URL (weak password
or missing/disabled TLS), debug mode, MIME spoofing risks, and exposed binds.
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
    "", "changeme", "secret", "password", "zipline", "123456", "admin",
    "test", "dev", "default", "replace_me", "supersecret", "example",
}
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "postgres", "postgresql", "db"}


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
                "ZP-PARSE-001", "LOW", "SYNTAX",
                f"Malformed line {lineno} missing '='.",
                "Fix or comment out malformed .env lines.", lineno,
            ))
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", k):
            findings.append(Finding(
                "ZP-PARSE-002", "LOW", k or "SYNTAX",
                f"Invalid variable name '{k}' at line {lineno}.",
                "Use standard POSIX variable names.", lineno,
            ))
            continue
        val = _unquote(v.strip())
        if k in env:
            findings.append(Finding(
                "ZP-PARSE-003", "LOW", k,
                f"Duplicate key '{k}' at line {lineno} (previous at line {env[k][1]}).",
                "Remove duplicate key definitions.", lineno,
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

    # 1. CORE_SECRET (cookie/session signing secret)
    if "CORE_SECRET" not in env:
        findings.append(Finding(
            "ZP-SEC-001", "CRITICAL", "CORE_SECRET",
            "Missing required CORE_SECRET for session cookie signing.",
            "Set CORE_SECRET to a 32+ character random value (`openssl rand -hex 32`).",
        ))
    else:
        sec, ln = env["CORE_SECRET"]
        if sec.lower() in WEAK_SECRETS or len(sec) < 32 or len(set(sec)) < 8:
            findings.append(Finding(
                "ZP-SEC-001", "CRITICAL", "CORE_SECRET",
                f"Weak CORE_SECRET (len={len(sec)}).",
                "Rotate CORE_SECRET using `openssl rand -hex 32`.", ln,
            ))

    # 2. DATABASE_URL
    if "DATABASE_URL" not in env:
        findings.append(Finding(
            "ZP-DB-001", "HIGH", "DATABASE_URL",
            "DATABASE_URL is not configured.",
            "Configure PostgreSQL DATABASE_URL with strong credentials and TLS.",
        ))
    else:
        db_url, ln = env["DATABASE_URL"]
        try:
            parsed = urlparse(db_url)
        except ValueError:
            findings.append(Finding(
                "ZP-DB-002", "HIGH", "DATABASE_URL",
                "DATABASE_URL is not a valid URI.",
                "Verify URI syntax and URL-encode special characters.", ln,
            ))
            parsed = None
        if parsed is not None:
            pwd = parsed.password or ""
            if not pwd or pwd.lower() in WEAK_SECRETS or len(pwd) < 12:
                findings.append(Finding(
                    "ZP-DB-003", "HIGH", "DATABASE_URL",
                    "PostgreSQL password in DATABASE_URL is missing, default, or < 12 characters.",
                    "Use a strong 16+ character database password.", ln,
                ))
            qs = parse_qs(parsed.query)
            sslmode = (qs.get("sslmode", [""])[0]).lower()
            host = parsed.hostname
            if not _is_internal(host):
                if sslmode == "disable":
                    findings.append(Finding(
                        "ZP-DB-004", "CRITICAL", "DATABASE_URL",
                        f"Remote PostgreSQL host '{host}' explicitly disables TLS (sslmode=disable).",
                        "Set sslmode=require or sslmode=verify-full.", ln,
                    ))
                elif sslmode not in {"require", "verify-ca", "verify-full"}:
                    findings.append(Finding(
                        "ZP-DB-005", "HIGH", "DATABASE_URL",
                        f"Remote PostgreSQL host '{host}' does not enforce strict TLS.",
                        "Append ?sslmode=require (or verify-full) to DATABASE_URL.", ln,
                    ))

    # 3. CORE_RETURN_HTTPS
    if "CORE_RETURN_HTTPS" in env and env["CORE_RETURN_HTTPS"][0].lower() in {"false", "0", "no", "off"}:
        findings.append(Finding(
            "ZP-NET-001", "HIGH", "CORE_RETURN_HTTPS",
            "CORE_RETURN_HTTPS=false causes generated share links to use cleartext HTTP.",
            "Set CORE_RETURN_HTTPS=true behind HTTPS.", env["CORE_RETURN_HTTPS"][1],
        ))

    # 4. Open registration
    if "FEATURES_USER_REGISTRATION" in env and env["FEATURES_USER_REGISTRATION"][0].lower() in {"true", "1", "yes", "on"}:
        findings.append(Finding(
            "ZP-AUTH-001", "HIGH", "FEATURES_USER_REGISTRATION",
            "FEATURES_USER_REGISTRATION=true allows arbitrary public users to register and upload files.",
            "Set FEATURES_USER_REGISTRATION=false and use invite tokens instead.",
            env["FEATURES_USER_REGISTRATION"][1],
        ))

    # 5. Debug logging
    if "CORE_DEBUG" in env and env["CORE_DEBUG"][0].lower() in {"true", "1", "yes", "on"}:
        findings.append(Finding(
            "ZP-LOG-001", "MEDIUM", "CORE_DEBUG",
            "CORE_DEBUG=true enables verbose debugging logs in production.",
            "Set CORE_DEBUG=false in production.", env["CORE_DEBUG"][1],
        ))

    # 6. Uploader MIME trust & XSS surface
    if "UPLOADER_ASSUME_MIMES" in env and env["UPLOADER_ASSUME_MIMES"][0].lower() in {"true", "1", "yes", "on"}:
        findings.append(Finding(
            "ZP-XSS-001", "MEDIUM", "UPLOADER_ASSUME_MIMES",
            "UPLOADER_ASSUME_MIMES=true trusts client/extension MIME types, increasing stored-XSS risk for HTML/SVG uploads.",
            "Disable UPLOADER_ASSUME_MIMES or serve uploads from an isolated sandbox domain.",
            env["UPLOADER_ASSUME_MIMES"][1],
        ))

    # 7. Host binding
    if "CORE_HOST" in env and env["CORE_HOST"][0].strip() in {"0.0.0.0", "::"}:
        findings.append(Finding(
            "ZP-NET-002", "LOW", "CORE_HOST",
            f"CORE_HOST binds to {env['CORE_HOST'][0]}; verify firewall/TLS reverse proxy is in front.",
            "Bind to 127.0.0.1 when running behind a local reverse proxy.", env["CORE_HOST"][1],
        ))

    # 8. Weak default admin password if explicitly set
    if "CORE_DEFAULT_ADMIN_PASSWORD" in env:
        p, ln = env["CORE_DEFAULT_ADMIN_PASSWORD"]
        if p.lower() in WEAK_SECRETS or len(p) < 12:
            findings.append(Finding(
                "ZP-AUTH-002", "CRITICAL", "CORE_DEFAULT_ADMIN_PASSWORD",
                "Weak or default CORE_DEFAULT_ADMIN_PASSWORD configured.",
                "Use a 16+ char admin password and remove bootstrap env vars after initial setup.", ln,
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
    export CORE_SECRET="zipline"
    DATABASE_URL=postgres://zipline:postgres@db.example.net:5432/zipline?sslmode=disable
    CORE_RETURN_HTTPS=false
    FEATURES_USER_REGISTRATION=true
    CORE_DEBUG=true
    UPLOADER_ASSUME_MIMES=true
    CORE_HOST=0.0.0.0
    CORE_DEFAULT_ADMIN_PASSWORD=admin
    """
    bad = audit_env(bad_env)
    ids = {f.rule_id for f in bad}
    expected = {
        "ZP-SEC-001", "ZP-DB-003", "ZP-DB-004", "ZP-NET-001",
        "ZP-AUTH-001", "ZP-LOG-001", "ZP-XSS-001", "ZP-NET-002", "ZP-AUTH-002",
    }
    assert not (expected - ids), f"Missing rules: {expected - ids}"

    good_env = """
    CORE_SECRET=1c4e6b8d0f2a4c6e8b0d2f4a6c8e0b2d4f6a8c0e2b4d6f8a
    DATABASE_URL=postgres://zipline:Str0ng_Zp_Pass2026@db.example.net:5432/zipline?sslmode=verify-full
    CORE_RETURN_HTTPS=true
    FEATURES_USER_REGISTRATION=false
    CORE_DEBUG=false
    UPLOADER_ASSUME_MIMES=false
    CORE_HOST=127.0.0.1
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
    parser = argparse.ArgumentParser(description="Audit Zipline .env configuration for security issues.")
    parser.add_argument("env_file", nargs="?", help="Path to Zipline .env file")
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
        print(f"Zipline Security Audit: {args.env_file}")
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
