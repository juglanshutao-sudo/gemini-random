#!/usr/bin/env python3
"""ArchiveBox (.env / ArchiveBox.conf) Security & Hardening Auditor.

Audits self-hosted ArchiveBox web archiver configurations against OWASP,
CIS Docker, and ArchiveBox official security best practices.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import parse_qs, urlparse


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
WEAK_SECRETS = {
    "", "changeme", "secret", "password", "admin", "archivebox",
    "default", "test", "123456", "insecure", "django-insecure-changeme",
    "your-secret-key", "replace-me", "changeme123",
}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0", "db", "postgres", "archivebox"}


def parse_env_text(text: str) -> Dict[str, str]:
    """Parse .env / ArchiveBox.conf KEY=VALUE pairs safely."""
    cfg: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("["):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key or not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key):
            continue
        if len(val) >= 2 and val[0] in ('"', "'"):
            quote = val[0]
            out_chars: List[str] = []
            i = 1
            escaped = False
            closed = False
            while i < len(val):
                ch = val[i]
                if escaped:
                    out_chars.append(ch)
                    escaped = False
                elif ch == "\\" and quote == '"':
                    escaped = True
                elif ch == quote:
                    closed = True
                    break
                else:
                    out_chars.append(ch)
                i += 1
            val = "".join(out_chars) if closed else val[1:]
        else:
            # Strip trailing inline comment preceded by whitespace
            m = re.search(r"\s+#", val)
            if m:
                val = val[: m.start()].rstrip()
        cfg[key] = val
    return cfg


def _is_true(val: str | None, default: bool = False) -> bool:
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def _is_weak_secret(val: str) -> bool:
    low = val.strip().lower()
    if low in WEAK_SECRETS or len(val.strip()) < 24:
        return True
    if low.startswith("django-insecure-"):
        return True
    return False


def audit_config(cfg: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # ABX-001: Django DEBUG enabled
    if _is_true(cfg.get("DEBUG"), default=False):
        findings.append(Finding(
            "ABX-001", "CRITICAL", "DEBUG",
            "DEBUG=True exposes Django stack traces, local variables, and settings in HTTP error pages.",
            "Set DEBUG=False in production ArchiveBox.conf / .env.",
        ))

    # ABX-002: Weak or default SECRET_KEY
    secret_key = cfg.get("SECRET_KEY", "")
    if "SECRET_KEY" in cfg:
        if _is_weak_secret(secret_key):
            findings.append(Finding(
                "ABX-002", "CRITICAL", "SECRET_KEY",
                "SECRET_KEY is weak, short (<24 chars), or uses a default/insecure Django prefix.",
                "Generate a random >=50-character cryptographic secret (e.g., python3 -c 'import secrets; print(secrets.token_urlsafe(48))').",
            ))
    else:
        findings.append(Finding(
            "ABX-002", "MEDIUM", "SECRET_KEY",
            "SECRET_KEY is not explicitly set; relying on auto-generated file secrets can break across stateless restarts.",
            "Explicitly set a strong >=50-character SECRET_KEY via environment or secrets manager.",
        ))

    # ABX-003: Public Add / Public Index / Public Snapshots exposure
    if _is_true(cfg.get("PUBLIC_ADD_VIEW"), default=False):
        findings.append(Finding(
            "ABX-003", "CRITICAL", "PUBLIC_ADD_VIEW",
            "PUBLIC_ADD_VIEW=True allows unauthenticated users to submit arbitrary URLs, enabling SSRF and disk exhaustion.",
            "Set PUBLIC_ADD_VIEW=False and require authenticated staff accounts to archive URLs.",
        ))

    if _is_true(cfg.get("PUBLIC_INDEX"), default=False) or _is_true(cfg.get("PUBLIC_SNAPSHOTS"), default=False):
        findings.append(Finding(
            "ABX-004", "HIGH", "PUBLIC_INDEX/PUBLIC_SNAPSHOTS",
            "Public index or snapshot browsing is enabled, exposing archived private pages, cookies, or internal sites.",
            "Set PUBLIC_INDEX=False and PUBLIC_SNAPSHOTS=False unless intentionally operating a public archive.",
        ))

    # ABX-005: Wildcard ALLOWED_HOSTS
    allowed_hosts = cfg.get("ALLOWED_HOSTS", "")
    if allowed_hosts.strip() == "*" or "*" in [h.strip() for h in allowed_hosts.split(",")]:
        findings.append(Finding(
            "ABX-005", "HIGH", "ALLOWED_HOSTS",
            "ALLOWED_HOSTS contains wildcard '*', enabling HTTP Host header injection and cache poisoning.",
            "Restrict ALLOWED_HOSTS to explicit domain names (e.g., archive.example.com).",
        ))

    # ABX-006: Chrome sandbox disabled or TLS verification disabled
    if _is_true(cfg.get("CHROME_SANDBOX"), default=True) is False and "CHROME_SANDBOX" in cfg:
        findings.append(Finding(
            "ABX-006", "HIGH", "CHROME_SANDBOX",
            "CHROME_SANDBOX=False disables Chromium OS sandboxing while rendering untrusted archived web pages.",
            "Enable CHROME_SANDBOX=True and run the container with appropriate seccomp/user-namespace isolation.",
        ))

    if "CHECK_SSL_VALIDITY" in cfg and not _is_true(cfg.get("CHECK_SSL_VALIDITY"), default=True):
        findings.append(Finding(
            "ABX-007", "HIGH", "CHECK_SSL_VALIDITY",
            "CHECK_SSL_VALIDITY=False disables TLS certificate validation when fetching pages, enabling MITM attacks.",
            "Set CHECK_SSL_VALIDITY=True to enforce valid TLS certificates.",
        ))

    # ABX-008: Over-permissive CSRF_TRUSTED_ORIGINS or HTTP origins
    csrf_origins = cfg.get("CSRF_TRUSTED_ORIGINS", "")
    if csrf_origins:
        for origin in [o.strip() for o in csrf_origins.split(",") if o.strip()]:
            parsed_orig = urlparse(origin)
            orig_host = (parsed_orig.hostname or "").lower()
            if parsed_orig.scheme == "http" and orig_host not in LOCAL_HOSTS:
                findings.append(Finding(
                    "ABX-008", "HIGH", "CSRF_TRUSTED_ORIGINS",
                    f"CSRF_TRUSTED_ORIGINS trusts non-HTTPS origin '{origin}'.",
                    "Use https:// origins only for CSRF_TRUSTED_ORIGINS.",
                ))
            elif "*" in origin:
                findings.append(Finding(
                    "ABX-008", "MEDIUM", "CSRF_TRUSTED_ORIGINS",
                    f"CSRF_TRUSTED_ORIGINS contains wildcard pattern '{origin}'.",
                    "Specify exact trusted HTTPS origins without wildcards.",
                ))

    # ABX-009: Reverse proxy auth header trust without loopback binding
    rev_hdr = cfg.get("REVERSE_PROXY_USER_HEADER", "").strip()
    if rev_hdr and rev_hdr.lower() not in {"0", "false", "no", "off", "none"}:
        whitelisted = cfg.get("REVERSE_PROXY_WHITELIST", "").strip()
        if not whitelisted or whitelisted in {"*", "0.0.0.0/0"}:
            findings.append(Finding(
                "ABX-009", "CRITICAL", "REVERSE_PROXY_USER_HEADER",
                "REVERSE_PROXY_USER_HEADER is configured without a restrictive REVERSE_PROXY_WHITELIST, allowing auth bypass via spoofed headers.",
                "Set REVERSE_PROXY_WHITELIST to the exact reverse proxy IP/CIDR (e.g., 127.0.0.1/32 or internal proxy subnet).",
            ))

    # ABX-010: Plaintext proxy or remote DB credentials / missing SSL
    for proxy_key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        pval = cfg.get(proxy_key, "").strip()
        if pval:
            try:
                parsed = urlparse(pval)
                if parsed.password:
                    findings.append(Finding(
                        "ABX-010", "MEDIUM", proxy_key,
                        f"{proxy_key} embeds credentials directly in the URL.",
                        "Inject proxy credentials via a secret store or authenticated local egress proxy.",
                    ))
                if parsed.scheme == "http" and parsed.hostname and parsed.hostname not in LOCAL_HOSTS:
                    findings.append(Finding(
                        "ABX-010", "LOW", proxy_key,
                        f"{proxy_key} uses unencrypted HTTP transport to remote proxy '{parsed.hostname}'.",
                        "Prefer an HTTPS or WireGuard-tunneled egress proxy.",
                    ))
            except ValueError:
                findings.append(Finding(
                    "ABX-010", "MEDIUM", proxy_key,
                    f"{proxy_key} has a malformed URL value.",
                    "Fix the proxy URL syntax (scheme://host:port).",
                ))

    # ABX-011: Remote DATABASE_URL without TLS
    db_url = cfg.get("DATABASE_URL", "").strip()
    if db_url:
        try:
            parsed = urlparse(db_url)
            host = (parsed.hostname or "").lower()
            if parsed.scheme.startswith("postgres") and host and host not in LOCAL_HOSTS:
                qs = parse_qs((parsed.query or "").lower())
                sslmodes = qs.get("sslmode", [])
                if not any(m in {"require", "verify-ca", "verify-full"} for m in sslmodes):
                    findings.append(Finding(
                        "ABX-011", "HIGH", "DATABASE_URL",
                        f"Remote PostgreSQL DATABASE_URL ('{host}') does not enforce TLS (sslmode=require/verify-full).",
                        "Append ?sslmode=verify-full (or sslmode=require) to DATABASE_URL.",
                    ))
        except ValueError:
            findings.append(Finding(
                "ABX-011", "HIGH", "DATABASE_URL",
                "DATABASE_URL is malformed and could not be parsed.",
                "Provide a valid RFC 3986 database connection URI.",
            ))

    # ABX-012: Dangerous custom extractor / media binary overrides or root PUID
    if cfg.get("PUID", "").strip() == "0" or cfg.get("PGID", "").strip() == "0":
        findings.append(Finding(
            "ABX-012", "HIGH", "PUID/PGID",
            "ArchiveBox is configured to run as root (PUID=0 or PGID=0).",
            "Set PUID and PGID to a dedicated non-root UID/GID (e.g., 911 or 1000).",
        ))

    if _is_true(cfg.get("SAVE_COOKIES"), default=False) or cfg.get("COOKIES_FILE", "").strip():
        findings.append(Finding(
            "ABX-013", "MEDIUM", "COOKIES_FILE",
            "Session cookies file is configured for archiving; ensure file permissions are 0600 and snapshots are private.",
            "Keep PUBLIC_SNAPSHOTS=False and restrict COOKIES_FILE permissions to 0600.",
        ))

    findings.sort(key=lambda f: (SEVERITY_ORDER.get(f.severity, 9), f.rule_id))
    return findings


def summarize(findings: List[Finding]) -> Dict[str, object]:
    counts = {s: 0 for s in SEVERITY_ORDER}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    score = max(
        0,
        100 - counts["CRITICAL"] * 25 - counts["HIGH"] * 12 - counts["MEDIUM"] * 6 - counts["LOW"] * 2,
    )
    return {
        "total_findings": len(findings),
        "severity_counts": counts,
        "security_score": score,
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> Tuple[bool, str]:
    insecure_env = """
    export DEBUG="True"
    SECRET_KEY="django-insecure-changeme"
    PUBLIC_ADD_VIEW=True # open to internet
    PUBLIC_INDEX=True
    ALLOWED_HOSTS=*
    CHROME_SANDBOX=False
    CHECK_SSL_VALIDITY=False
    CSRF_TRUSTED_ORIGINS=http://archive.example.com
    REVERSE_PROXY_USER_HEADER=X-Remote-User
    REVERSE_PROXY_WHITELIST=0.0.0.0/0
    DATABASE_URL=postgres://abx:pass@db.prod.internal:5432/abx?sslmode=disable
    PUID=0
    """
    hardened_env = """
    DEBUG=False
    SECRET_KEY="9f8e7d6c5b4a39281716151413121110aabbccddeeff00112233445566"
    PUBLIC_ADD_VIEW=False
    PUBLIC_INDEX=False
    PUBLIC_SNAPSHOTS=False
    ALLOWED_HOSTS=archive.example.com
    CHROME_SANDBOX=True
    CHECK_SSL_VALIDITY=True
    CSRF_TRUSTED_ORIGINS=https://archive.example.com
    REVERSE_PROXY_USER_HEADER=X-Remote-User
    REVERSE_PROXY_WHITELIST=127.0.0.1/32
    DATABASE_URL=postgres://abx:pass@db.prod.internal:5432/abx?sslmode=verify-full
    PUID=911
    PGID=911
    """
    edge_env = r'''
    SECRET_KEY="quoted \"escaped\" #notcomment 1234567890abcdef1234567890"
    HTTP_PROXY="http://[::1"
    DATABASE_URL="postgres://[::1"
    '''
    f_bad = audit_config(parse_env_text(insecure_env))
    f_good = audit_config(parse_env_text(hardened_env))
    f_edge = audit_config(parse_env_text(edge_env))

    bad_ids = {f.rule_id for f in f_bad}
    expected_bad = {"ABX-001", "ABX-002", "ABX-003", "ABX-004", "ABX-005", "ABX-006", "ABX-007", "ABX-008", "ABX-009", "ABX-011", "ABX-012"}
    assert expected_bad.issubset(bad_ids), f"Missing expected bad rules: {expected_bad - bad_ids}"
    assert len(f_good) == 0, f"Hardened config should have 0 findings, got {f_good}"
    edge_ids = {f.rule_id for f in f_edge}
    assert "ABX-010" in edge_ids and "ABX-011" in edge_ids, f"Edge malformed URL checks failed: {edge_ids}"
    assert "ABX-002" not in edge_ids, "Escaped-quote SECRET_KEY should not trigger ABX-002"
    return True, f"PASS (insecure={len(f_bad)} findings, hardened=0, edge_malformed_handled=2)"


def main() -> int:
    ap = argparse.ArgumentParser(description="ArchiveBox .env / ArchiveBox.conf Security Auditor")
    ap.add_argument("config_path", nargs="?", help="Path to .env or ArchiveBox.conf")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()

    if args.self_test:
        ok, msg = run_self_test()
        print(msg)
        return 0 if ok else 1

    if not args.config_path:
        ap.error("Provide config_path or --self-test")

    text = Path(args.config_path).read_text(encoding="utf-8")
    findings = audit_config(parse_env_text(text))
    report = summarize(findings)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"ArchiveBox Security Score: {report['security_score']}/100 ({report['total_findings']} findings)")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message}\n  Fix: {f.remediation}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
