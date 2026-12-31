#!/usr/bin/env python3
"""Appsmith Self-Hosted .env Security Auditor (v1.0).

Audits self-hosted Appsmith docker.env / .env configurations for encryption salt/password
entropy, MongoDB/Redis credentials, HTTPS custom domains, public signup/admin restrictions,
and TLS/sandbox hardening.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List
from urllib.parse import parse_qs, unquote, urlparse

WEAK = {
    "", "secret", "password", "changeme", "appsmith", "admin", "default",
    "123456", "test", "your_password", "your_salt", "abcd1234",
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


def parse_env_text(text: str) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if re.match(r"^export\s+", line):
            line = re.sub(r"^export\s+", "", line, count=1).strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if v and v[0] in ("'", '"'):
            q = v[0]
            end = v.find(q, 1)
            if end != -1:
                v = v[1:end]
        else:
            if " #" in v:
                v = v.split(" #", 1)[0].strip()
            elif "\t#" in v:
                v = v.split("\t#", 1)[0].strip()
        env[k] = v
    return env


def _is_weak(val: str, min_len: int = 24) -> bool:
    s = val.strip()
    return s.lower() in WEAK or len(s) < min_len or len(set(s)) < 8


def audit_env(env: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # 1. Encryption password and salt
    enc_pw = env.get("APPSMITH_ENCRYPTION_PASSWORD", "")
    enc_salt = env.get("APPSMITH_ENCRYPTION_SALT", "")
    if _is_weak(enc_pw, 24):
        findings.append(Finding(
            "ASM-ENC-PW", "CRITICAL", "APPSMITH_ENCRYPTION_PASSWORD",
            "APPSMITH_ENCRYPTION_PASSWORD is missing, weak, or shorter than 24 characters.",
            "Generate a 32+ char high-entropy APPSMITH_ENCRYPTION_PASSWORD and back it up securely.",
        ))
    if _is_weak(enc_salt, 24):
        findings.append(Finding(
            "ASM-ENC-SALT", "CRITICAL", "APPSMITH_ENCRYPTION_SALT",
            "APPSMITH_ENCRYPTION_SALT is missing, weak, or shorter than 24 characters.",
            "Generate a unique 32+ char high-entropy APPSMITH_ENCRYPTION_SALT.",
        ))
    if enc_pw and enc_salt and enc_pw == enc_salt:
        findings.append(Finding(
            "ASM-ENC-SAME", "HIGH", "APPSMITH_ENCRYPTION_SALT",
            "APPSMITH_ENCRYPTION_SALT must not equal APPSMITH_ENCRYPTION_PASSWORD.",
            "Use independent random values for encryption password and salt.",
        ))

    # 2. MongoDB URI credentials & TLS
    mongo_uri = env.get("APPSMITH_MONGODB_URI", "")
    if mongo_uri:
        p = urlparse(mongo_uri)
        mpw = unquote(p.password or "")
        if not mpw or _is_weak(mpw, 16):
            findings.append(Finding(
                "ASM-MONGO-PASS", "CRITICAL", "APPSMITH_MONGODB_URI",
                "APPSMITH_MONGODB_URI is missing a strong 16+ char password.",
                "Enable MongoDB authentication with a strong random password.",
            ))
        if p.hostname and p.hostname.lower() not in {"localhost", "127.0.0.1", "::1", "mongo"}:
            qs = {k.lower(): [v.lower() for v in vals] for k, vals in parse_qs(p.query).items()}
            has_tls = ("true" in qs.get("tls", [])) or ("true" in qs.get("ssl", [])) or p.scheme == "mongodb+srv"
            if not has_tls:
                findings.append(Finding(
                    "ASM-MONGO-TLS", "HIGH", "APPSMITH_MONGODB_URI",
                    "External MongoDB URI does not enforce TLS (tls=true or mongodb+srv).",
                    "Add tls=true or use mongodb+srv:// for external MongoDB hosts.",
                ))

    # 3. Redis URI auth
    redis_url = env.get("APPSMITH_REDIS_URL", "")
    if redis_url:
        rp = urlparse(redis_url)
        rpw = unquote(rp.password or "")
        if (rp.hostname or "").lower() not in {"localhost", "127.0.0.1", "::1", "redis"}:
            if _is_weak(rpw, 16):
                findings.append(Finding(
                    "ASM-REDIS-PASS", "HIGH", "APPSMITH_REDIS_URL",
                    "External APPSMITH_REDIS_URL lacks a strong 16+ char password.",
                    "Configure Redis AUTH and use rediss:// with a 16+ char password.",
                ))
            if rp.scheme != "rediss":
                findings.append(Finding(
                    "ASM-REDIS-TLS", "HIGH", "APPSMITH_REDIS_URL",
                    "External APPSMITH_REDIS_URL does not use rediss:// TLS.",
                    "Switch APPSMITH_REDIS_URL to rediss:// for encrypted transport.",
                ))

    # 4. Signup & Admin restrictions
    if env.get("APPSMITH_SIGNUP_DISABLED", "false").lower() != "true" and not env.get("APPSMITH_SIGNUP_ALLOWED_DOMAINS", "").strip():
        findings.append(Finding(
            "ASM-OPEN-SIGNUP", "HIGH", "APPSMITH_SIGNUP_DISABLED",
            "Open public signup is enabled without APPSMITH_SIGNUP_ALLOWED_DOMAINS restriction.",
            "Set APPSMITH_SIGNUP_DISABLED=true or restrict APPSMITH_SIGNUP_ALLOWED_DOMAINS to corporate domains.",
        ))

    allowed_domains = env.get("APPSMITH_SIGNUP_ALLOWED_DOMAINS", "")
    if any(tok.strip() in {"*", ".*"} or tok.strip().startswith("*.") for tok in allowed_domains.split(",") if tok.strip()):
        findings.append(Finding(
            "ASM-DOMAIN-WILDCARD", "HIGH", "APPSMITH_SIGNUP_ALLOWED_DOMAINS",
            "Wildcard domain detected in APPSMITH_SIGNUP_ALLOWED_DOMAINS.",
            "List explicit corporate email domains without wildcards.",
        ))

    if not env.get("APPSMITH_ADMIN_EMAILS", "").strip():
        findings.append(Finding(
            "ASM-ADMIN-EMPTY", "MEDIUM", "APPSMITH_ADMIN_EMAILS",
            "APPSMITH_ADMIN_EMAILS is unset; initial admin governance is not pinned.",
            "Explicitly set APPSMITH_ADMIN_EMAILS to authorized administrator addresses.",
        ))

    # 5. Custom domain HTTPS & Frame ancestors
    if env.get("APPSMITH_DISABLE_IFRAME_WIDGET_SANDBOX", "").lower() == "true":
        findings.append(Finding(
            "ASM-IFRAME-UNSANDBOXED", "CRITICAL", "APPSMITH_DISABLE_IFRAME_WIDGET_SANDBOX",
            "APPSMITH_DISABLE_IFRAME_WIDGET_SANDBOX=true removes iframe sandbox isolation.",
            "Set APPSMITH_DISABLE_IFRAME_WIDGET_SANDBOX=false.",
        ))

    frame_anc = env.get("APPSMITH_ALLOWED_FRAME_ANCESTORS", "").strip()
    if "*" in frame_anc.split():
        findings.append(Finding(
            "ASM-FRAME-WILDCARD", "HIGH", "APPSMITH_ALLOWED_FRAME_ANCESTORS",
            "APPSMITH_ALLOWED_FRAME_ANCESTORS=* allows clickjacking from any origin.",
            "Restrict APPSMITH_ALLOWED_FRAME_ANCESTORS to 'self' or explicit trusted HTTPS origins.",
        ))

    if env.get("APPSMITH_DISABLE_TELEMETRY", "").lower() != "true":
        findings.append(Finding(
            "ASM-TELEMETRY", "LOW", "APPSMITH_DISABLE_TELEMETRY",
            "Telemetry is enabled by default.",
            "Set APPSMITH_DISABLE_TELEMETRY=true for private enterprise deployments.",
        ))

    return findings


def run_self_test() -> None:
    insecure = """
    export APPSMITH_ENCRYPTION_PASSWORD=appsmith # weak
    APPSMITH_ENCRYPTION_SALT=appsmith
    APPSMITH_MONGODB_URI=mongodb://user:pass@mongo.corp.example:27017/appsmith
    APPSMITH_REDIS_URL=redis://redis.corp.example:6379
    APPSMITH_SIGNUP_DISABLED=false
    APPSMITH_DISABLE_IFRAME_WIDGET_SANDBOX=true
    APPSMITH_ALLOWED_FRAME_ANCESTORS=*
    """
    f_bad = audit_env(parse_env_text(insecure))
    ids = {f.rule_id for f in f_bad}
    for req in ("ASM-ENC-PW", "ASM-ENC-SALT", "ASM-ENC-SAME", "ASM-MONGO-PASS",
                "ASM-MONGO-TLS", "ASM-REDIS-PASS", "ASM-OPEN-SIGNUP",
                "ASM-IFRAME-UNSANDBOXED", "ASM-FRAME-WILDCARD"):
        assert req in ids, f"Missing {req}; got {ids}"

    hardened = """
    export APPSMITH_ENCRYPTION_PASSWORD="K9mP2vQ8xL4nR7tW1zC5bH3jF6gD0sA9" # prod
    APPSMITH_ENCRYPTION_SALT="Z2xC4vB6nM8aS0dF1gH3jK5lQ7wE9rT1"
    APPSMITH_MONGODB_URI=mongodb+srv://asm_svc:P9%23kL2mN5qR8tV1wX4z@cluster0.corp.example/appsmith
    APPSMITH_REDIS_URL=rediss://:R4mT8vN2pQ6xK9wL1zC3@redis.corp.example:6379
    APPSMITH_SIGNUP_DISABLED=true
    APPSMITH_ADMIN_EMAILS=secops@corp.example
    APPSMITH_DISABLE_IFRAME_WIDGET_SANDBOX=false
    APPSMITH_ALLOWED_FRAME_ANCESTORS='self'
    APPSMITH_DISABLE_TELEMETRY=true
    """
    f_ok = audit_env(parse_env_text(hardened))
    assert len(f_ok) == 0, f"Expected 0 findings on hardened config, got {f_ok}"
    print(f"SELF-TEST PASS: insecure_findings={len(f_bad)}, hardened_findings={len(f_ok)}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Appsmith self-hosted .env security auditor")
    ap.add_argument("env_file", nargs="?", help="Path to .env file")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.env_file:
        ap.error("Provide an env_file or --self-test")
    env = parse_env_text(Path(args.env_file).read_text(encoding="utf-8"))
    findings = audit_env(env)
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message} -> {f.remediation}")
        print(f"Total findings: {len(findings)}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
