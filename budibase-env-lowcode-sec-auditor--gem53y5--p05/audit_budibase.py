#!/usr/bin/env python3
"""Budibase Self-Hosted .env Security Auditor (v1.0).

Audits self-hosted Budibase deployment .env files against official hardening
guidance (JWT_SECRET, API_ENCRYPTION_KEY, INTERNAL_API_KEY, CouchDB/MinIO/Redis
credentials, TLS/HTTPS PUBLIC_URL, CORS/cookie security, and registration exposure).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import unquote, urlparse

WEAK_SECRETS = {
    "", "secret", "changeme", "change_me", "password", "admin", "budibase",
    "testsecret", "jwtsecret", "mysecret", "123456", "default", "minioadmin",
    "redis", "couchdb", "replace_me", "your_secret_here",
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


def _is_weak(val: str, min_len: int = 32) -> bool:
    low = val.strip().lower()
    if low in WEAK_SECRETS or len(val.strip()) < min_len:
        return True
    if len(set(val.strip())) < 8:
        return True
    return False


def _is_loopback(host: str) -> bool:
    h = (host or "").lower().strip("[]")
    return h in {"localhost", "127.0.0.1", "::1"}


def audit_env(env: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # 1. Core cryptographic secrets
    for key in ("JWT_SECRET", "API_ENCRYPTION_KEY", "INTERNAL_API_KEY"):
        val = env.get(key, "")
        if _is_weak(val, 32):
            findings.append(Finding(
                rule_id=f"BB-{key}",
                severity="CRITICAL",
                key=key,
                message=f"{key} is missing, default/weak, or shorter than 32 high-entropy characters.",
                remediation=f"Generate a 32+ byte random secret for {key} (e.g., openssl rand -hex 32).",
            ))

    # 2. CouchDB credentials
    couch_pass = env.get("COUCH_DB_PASSWORD", "")
    couch_url = env.get("COUCH_DB_URL", "")
    if couch_url:
        parsed = urlparse(couch_url)
        u_pass = unquote(parsed.password or "") or couch_pass
        if not u_pass or _is_weak(u_pass, 16):
            findings.append(Finding(
                rule_id="BB-COUCH-URL-PASS",
                severity="CRITICAL",
                key="COUCH_DB_URL",
                message="COUCH_DB_URL/COUCH_DB_PASSWORD has missing or weak password.",
                remediation="Set a strong 16+ char password in COUCH_DB_URL or COUCH_DB_PASSWORD.",
            ))
        if parsed.scheme == "http" and not _is_loopback(parsed.hostname or "") and (parsed.hostname or "").lower() not in {"couchdb", "couchdb-service"}:
            findings.append(Finding(
                rule_id="BB-COUCH-TLS",
                severity="HIGH",
                key="COUCH_DB_URL",
                message="External COUCH_DB_URL uses unencrypted http://.",
                remediation="Use https:// for external CouchDB connections.",
            ))
    elif _is_weak(couch_pass, 16):
        findings.append(Finding(
            rule_id="BB-COUCH-PASS",
            severity="CRITICAL",
            key="COUCH_DB_PASSWORD",
            message="COUCH_DB_PASSWORD is missing or weaker than 16 characters.",
            remediation="Set COUCH_DB_PASSWORD to a random 16+ character secret.",
        ))

    # 3. MinIO / Object Storage credentials (skip if native AWS IAM without MinIO)
    minio_user = env.get("MINIO_ACCESS_KEY", "")
    minio_pass = env.get("MINIO_SECRET_KEY", "")
    if minio_user or minio_pass or env.get("MINIO_URL"):
        if minio_user.lower() in {"budibase", "minioadmin", "root", ""} and _is_weak(minio_pass, 16):
            findings.append(Finding(
                rule_id="BB-MINIO-CRED",
                severity="HIGH",
                key="MINIO_SECRET_KEY",
                message="MinIO uses default/weak access or secret credentials.",
                remediation="Rotate MINIO_ACCESS_KEY and set a 16+ char random MINIO_SECRET_KEY.",
            ))
        elif _is_weak(minio_pass, 16):
            findings.append(Finding(
                rule_id="BB-MINIO-SECRET",
                severity="HIGH",
                key="MINIO_SECRET_KEY",
                message="MINIO_SECRET_KEY is weak or shorter than 16 characters.",
                remediation="Use a high-entropy 16+ character MINIO_SECRET_KEY.",
            ))

    # 4. Redis password
    redis_pass = env.get("REDIS_PASSWORD", "")
    redis_url = env.get("REDIS_URL", "")
    if redis_url:
        ru = urlparse(redis_url)
        rp = unquote(ru.password or "") or redis_pass
        if _is_weak(rp, 16):
            findings.append(Finding(
                rule_id="BB-REDIS-URL-PASS",
                severity="HIGH",
                key="REDIS_URL",
                message="REDIS_URL lacks a strong password (16+ chars).",
                remediation="Require Redis AUTH with a 16+ char password.",
            ))
        if ru.scheme == "redis" and not _is_loopback(ru.hostname or "") and (ru.hostname or "").lower() not in {"redis", "redis-service"}:
            findings.append(Finding(
                rule_id="BB-REDIS-TLS",
                severity="HIGH",
                key="REDIS_URL",
                message="External REDIS_URL uses unencrypted redis:// instead of rediss://.",
                remediation="Enable TLS (rediss://) for external Redis connections.",
            ))
    elif _is_weak(redis_pass, 16):
        findings.append(Finding(
            rule_id="BB-REDIS-PASS",
            severity="HIGH",
            key="REDIS_PASSWORD",
            message="REDIS_PASSWORD is missing or weak.",
            remediation="Set REDIS_PASSWORD to a random 16+ character string.",
        ))

    # 5. HTTPS / PUBLIC_URL & Cookie domain
    platform_url = env.get("PLATFORM_URL", env.get("PUBLIC_URL", ""))
    if platform_url:
        p = urlparse(platform_url)
        if p.scheme != "https" and not _is_loopback(p.hostname or ""):
            findings.append(Finding(
                rule_id="BB-HTTP-PUBLIC",
                severity="HIGH",
                key="PLATFORM_URL",
                message=f"Non-HTTPS public URL configured: {platform_url}.",
                remediation="Serve Budibase exclusively over HTTPS behind TLS termination.",
            ))

    cookie_domain = env.get("COOKIE_DOMAIN", "").strip()
    if cookie_domain in {"*", ".*"} or cookie_domain.startswith("*."):
        findings.append(Finding(
            rule_id="BB-COOKIE-WILDCARD",
            severity="HIGH",
            key="COOKIE_DOMAIN",
            message=f"Overly broad wildcard COOKIE_DOMAIN={cookie_domain}.",
            remediation="Scope COOKIE_DOMAIN to a specific trusted domain without wildcards.",
        ))

    # 6. Debug / telemetry / unsafe toggles
    if env.get("ENABLE_ANALYTICS", "").lower() == "true":
        findings.append(Finding(
            rule_id="BB-ANALYTICS-ON",
            severity="LOW",
            key="ENABLE_ANALYTICS",
            message="ENABLE_ANALYTICS is enabled; review data governance policy.",
            remediation="Set ENABLE_ANALYTICS=false for air-gapped or privacy-sensitive deployments.",
        ))
    if env.get("NODE_TLS_REJECT_UNAUTHORIZED", "") == "0":
        findings.append(Finding(
            rule_id="BB-TLS-DISABLED",
            severity="CRITICAL",
            key="NODE_TLS_REJECT_UNAUTHORIZED",
            message="NODE_TLS_REJECT_UNAUTHORIZED=0 disables TLS certificate validation globally.",
            remediation="Remove NODE_TLS_REJECT_UNAUTHORIZED=0 and install trusted CA certificates.",
        ))
    if env.get("SELF_HOSTED", "true").lower() == "true" and env.get("DISABLE_ACCOUNT_PORTAL", "").lower() == "false":
        findings.append(Finding(
            rule_id="BB-PORTAL-EXPOSED",
            severity="MEDIUM",
            key="DISABLE_ACCOUNT_PORTAL",
            message="Account portal is explicitly enabled on a self-hosted instance.",
            remediation="Ensure account portal exposure is intentional and protected by SSO/MFA.",
        ))

    return findings


def run_self_test() -> None:
    insecure = """
    export JWT_SECRET=testsecret # inline comment
    API_ENCRYPTION_KEY=changeme
    INTERNAL_API_KEY=short
    COUCH_DB_USER=budibase
    COUCH_DB_PASSWORD=budibase
    MINIO_ACCESS_KEY=minioadmin
    MINIO_SECRET_KEY=minioadmin
    REDIS_PASSWORD=redis
    PLATFORM_URL=http://apps.corp.example.com
    COOKIE_DOMAIN=*.corp.example.com
    NODE_TLS_REJECT_UNAUTHORIZED=0
    """
    f_bad = audit_env(parse_env_text(insecure))
    ids = {f.rule_id for f in f_bad}
    for req in ("BB-JWT_SECRET", "BB-API_ENCRYPTION_KEY", "BB-INTERNAL_API_KEY",
                "BB-COUCH-PASS", "BB-MINIO-CRED", "BB-REDIS-PASS",
                "BB-HTTP-PUBLIC", "BB-COOKIE-WILDCARD", "BB-TLS-DISABLED"):
        assert req in ids, f"Missing expected finding {req}; got {ids}"

    hardened = """
    export JWT_SECRET="9f8a7b6c5d4e3f2a1b0c9d8e7f6a5b4c3d2e1f0a9b8c7d6e" # prod key
    API_ENCRYPTION_KEY=A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8S9t0
    INTERNAL_API_KEY=Z9y8X7w6V5u4T3s2R1q0P9o8N7m6L5k4J3i2H1g0
    COUCH_DB_URL=https://bb_svc:K8%23mP2vQ9xL4nR7tW1z@couch.internal:6984
    REDIS_URL=rediss://:R4mT8vN2pQ6xK9wL1zC3@redis.internal:6379
    PLATFORM_URL=https://apps.corp.example.com
    COOKIE_DOMAIN=apps.corp.example.com
    ENABLE_ANALYTICS=false
    """
    f_ok = audit_env(parse_env_text(hardened))
    assert len(f_ok) == 0, f"Expected 0 findings on hardened config, got {f_ok}"
    print(f"SELF-TEST PASS: insecure_findings={len(f_bad)}, hardened_findings={len(f_ok)}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Budibase self-hosted .env security auditor")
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
