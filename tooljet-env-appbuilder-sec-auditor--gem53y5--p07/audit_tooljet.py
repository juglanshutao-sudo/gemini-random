#!/usr/bin/env python3
"""ToolJet Self-Hosted .env Security Auditor (v1.0).

Audits self-hosted ToolJet .env configurations for LOCKBOX_MASTER_KEY (64-hex),
SECRET_KEY_BASE, Postgres credentials & SSL, TOOLJET_HOST HTTPS, public signup
controls, and telemetry/TLS hardening.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List
from urllib.parse import urlparse

WEAK = {
    "", "secret", "password", "changeme", "tooljet", "postgres", "admin",
    "default", "123456", "replace_with_lockbox_master_key",
    "replace_with_secret_key_base",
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
    s = val.strip()
    return s.lower() in WEAK or len(s) < min_len or len(set(s)) < 8


def _is_loopback(host: str) -> bool:
    return (host or "").lower().strip("[]") in {"localhost", "127.0.0.1", "::1"}


def audit_env(env: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # 1. LOCKBOX_MASTER_KEY must be 64 hex chars (32 bytes)
    lockbox = env.get("LOCKBOX_MASTER_KEY", "").strip()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", lockbox) or len(set(lockbox.lower())) < 8:
        findings.append(Finding(
            "TJ-LOCKBOX-KEY", "CRITICAL", "LOCKBOX_MASTER_KEY",
            "LOCKBOX_MASTER_KEY must be a high-entropy 64-character hex key (32 bytes).",
            "Generate with: openssl rand -hex 32.",
        ))

    # 2. SECRET_KEY_BASE
    skb = env.get("SECRET_KEY_BASE", "").strip()
    if _is_weak(skb, 64):
        findings.append(Finding(
            "TJ-SECRET-KEY-BASE", "CRITICAL", "SECRET_KEY_BASE",
            "SECRET_KEY_BASE is missing, weak, or shorter than 64 characters.",
            "Generate with: openssl rand -hex 64.",
        ))

    # 3. Postgres password & SSL
    pg_pass = env.get("PG_PASS", "")
    pg_host = env.get("PG_HOST", "")
    if _is_weak(pg_pass, 16):
        findings.append(Finding(
            "TJ-PG-PASS", "CRITICAL", "PG_PASS",
            "PG_PASS is missing or weaker than 16 characters.",
            "Set PG_PASS to a strong random 16+ character password.",
        ))
    if pg_host and not _is_loopback(pg_host) and pg_host.lower() not in {"postgres", "db"}:
        if env.get("PG_DB_SSL", "").lower() != "true":
            findings.append(Finding(
                "TJ-PG-SSL", "HIGH", "PG_DB_SSL",
                f"External PostgreSQL host ({pg_host}) configured without PG_DB_SSL=true.",
                "Set PG_DB_SSL=true for encrypted database connections.",
            ))

    # 4. TOOLJET_HOST HTTPS
    tj_host = env.get("TOOLJET_HOST", "")
    if tj_host:
        p = urlparse(tj_host)
        if p.scheme != "https" and not _is_loopback(p.hostname or ""):
            findings.append(Finding(
                "TJ-HTTP-HOST", "HIGH", "TOOLJET_HOST",
                f"Non-HTTPS TOOLJET_HOST configured: {tj_host}.",
                "Serve ToolJet over https:// in production.",
            ))

    # 5. Signup & Workspace exposure
    if env.get("DISABLE_SIGNUPS", "false").lower() != "true":
        findings.append(Finding(
            "TJ-OPEN-SIGNUPS", "HIGH", "DISABLE_SIGNUPS",
            "Public signups are enabled (DISABLE_SIGNUPS is not true).",
            "Set DISABLE_SIGNUPS=true and onboard users via SSO or admin invites.",
        ))

    # 6. Cookie & TLS safety
    if env.get("NODE_TLS_REJECT_UNAUTHORIZED", "") == "0":
        findings.append(Finding(
            "TJ-TLS-OFF", "CRITICAL", "NODE_TLS_REJECT_UNAUTHORIZED",
            "NODE_TLS_REJECT_UNAUTHORIZED=0 disables TLS verification globally.",
            "Remove NODE_TLS_REJECT_UNAUTHORIZED=0 and configure proper CA bundles.",
        ))

    if env.get("ENABLE_TOOLJET_DB", "").lower() == "true":
        tj_db_pass = env.get("TOOLJET_DB_PASS", "")
        if _is_weak(tj_db_pass, 16):
            findings.append(Finding(
                "TJ-DB-PASS", "HIGH", "TOOLJET_DB_PASS",
                "ENABLE_TOOLJET_DB=true but TOOLJET_DB_PASS is missing or weak.",
                "Set a strong 16+ char TOOLJET_DB_PASS.",
            ))

    if env.get("DISABLE_TOOLJET_TELEMETRY", "").lower() != "true":
        findings.append(Finding(
            "TJ-TELEMETRY", "LOW", "DISABLE_TOOLJET_TELEMETRY",
            "ToolJet telemetry is enabled.",
            "Set DISABLE_TOOLJET_TELEMETRY=true for enterprise privacy compliance.",
        ))

    return findings


def run_self_test() -> None:
    insecure = """
    export LOCKBOX_MASTER_KEY=replace_with_lockbox_master_key # placeholder
    SECRET_KEY_BASE=short_secret
    PG_HOST=pg.prod.example.com
    PG_PASS=postgres
    PG_DB_SSL=false
    TOOLJET_HOST=http://tooljet.prod.example.com
    DISABLE_SIGNUPS=false
    ENABLE_TOOLJET_DB=true
    TOOLJET_DB_PASS=tooljet
    NODE_TLS_REJECT_UNAUTHORIZED=0
    """
    f_bad = audit_env(parse_env_text(insecure))
    ids = {f.rule_id for f in f_bad}
    for req in ("TJ-LOCKBOX-KEY", "TJ-SECRET-KEY-BASE", "TJ-PG-PASS", "TJ-PG-SSL",
                "TJ-HTTP-HOST", "TJ-OPEN-SIGNUPS", "TJ-DB-PASS", "TJ-TLS-OFF"):
        assert req in ids, f"Missing {req}; got {ids}"

    hardened = """
    export LOCKBOX_MASTER_KEY="a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90" # 64 hex
    SECRET_KEY_BASE=9f8e7d6c5b4a39281706f5e4d3c2b1a09f8e7d6c5b4a39281706f5e4d3c2b1a0
    PG_HOST=pg.prod.example.com
    PG_PASS="K8#mP2vQ9xL4nR7tW1z"
    PG_DB_SSL=true
    TOOLJET_HOST=https://tooljet.prod.example.com
    DISABLE_SIGNUPS=true
    ENABLE_TOOLJET_DB=false
    DISABLE_TOOLJET_TELEMETRY=true
    """
    f_ok = audit_env(parse_env_text(hardened))
    assert len(f_ok) == 0, f"Expected 0 findings on hardened config, got {f_ok}"
    print(f"SELF-TEST PASS: insecure_findings={len(f_bad)}, hardened_findings={len(f_ok)}")


def main() -> int:
    ap = argparse.ArgumentParser(description="ToolJet self-hosted .env security auditor")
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
