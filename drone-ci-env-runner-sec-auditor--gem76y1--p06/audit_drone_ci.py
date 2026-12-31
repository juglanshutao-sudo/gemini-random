#!/usr/bin/env python3
"""Drone CI Server & Runner (.env) Security Auditor.

Audits self-hosted Drone CI server/runner environment configurations for
RPC secret strength, open registration, plaintext transport, privileged
containers, database TLS, and secret exposure.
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
    "", "changeme", "secret", "password", "drone", "supersecret",
    "test", "123456", "bea26a2221fd8090ea38720fc445eca6",  # Official Drone docs example!
}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0", "db", "postgres", "mysql", "drone-server"}


def parse_env_text(text: str) -> Dict[str, str]:
    cfg: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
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
            m = re.search(r"\s+#", val)
            if m:
                val = val[: m.start()].rstrip()
        cfg[key] = val
    return cfg


def _is_true(val: str | None, default: bool = False) -> bool:
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def audit_config(cfg: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # DRN-001: Weak or example DRONE_RPC_SECRET
    rpc_secret = cfg.get("DRONE_RPC_SECRET", "").strip()
    if not rpc_secret or rpc_secret.lower() in WEAK_SECRETS or len(rpc_secret) < 32 or len(set(rpc_secret)) < 8:
        findings.append(Finding(
            "DRN-001", "CRITICAL", "DRONE_RPC_SECRET",
            "DRONE_RPC_SECRET is missing, <32 chars, or matches a weak/documentation example value.",
            "Generate a fresh 32-byte hex secret via `openssl rand -hex 16` (or 32) and rotate on server & runners.",
        ))

    # DRN-002: Plaintext RPC protocol
    rpc_proto = cfg.get("DRONE_RPC_PROTO", "").strip().lower()
    if rpc_proto == "http":
        findings.append(Finding(
            "DRN-002", "HIGH", "DRONE_RPC_PROTO",
            "DRONE_RPC_PROTO=http transmits build logs, runner tokens, and CI secrets in plaintext.",
            "Set DRONE_RPC_PROTO=https and terminate TLS on the Drone server or ingress.",
        ))

    # DRN-003: Plaintext SERVER_PROTO
    srv_proto = cfg.get("DRONE_SERVER_PROTO", "").strip().lower()
    if srv_proto == "http":
        findings.append(Finding(
            "DRN-003", "HIGH", "DRONE_SERVER_PROTO",
            "DRONE_SERVER_PROTO=http exposes OAuth callbacks, session cookies, and webhooks over unencrypted HTTP.",
            "Set DRONE_SERVER_PROTO=https with valid TLS certificates.",
        ))

    # DRN-004: Open user registration without USER_FILTER
    if _is_true(cfg.get("DRONE_REGISTRATION_CLOSED"), default=False) is False and not cfg.get("DRONE_USER_FILTER", "").strip():
        findings.append(Finding(
            "DRN-004", "CRITICAL", "DRONE_USER_FILTER",
            "Neither DRONE_USER_FILTER nor DRONE_REGISTRATION_CLOSED=true is set; any GitHub/GitLab user can register and run pipelines.",
            "Set DRONE_USER_FILTER to trusted orgs/users or set DRONE_REGISTRATION_CLOSED=true.",
        ))

    # DRN-005: Unencrypted database secrets (DRONE_DATABASE_SECRET missing or weak)
    db_secret = cfg.get("DRONE_DATABASE_SECRET", "").strip()
    if "DRONE_DATABASE_DATASOURCE" in cfg or "DRONE_DATABASE_DRIVER" in cfg:
        if not db_secret or db_secret.lower() in WEAK_SECRETS or len(db_secret) < 32 or len(set(db_secret)) < 8:
            findings.append(Finding(
                "DRN-005", "HIGH", "DRONE_DATABASE_SECRET",
                "DRONE_DATABASE_SECRET is missing or weak; repository secrets stored in the database will not be strongly encrypted at rest.",
                "Set DRONE_DATABASE_SECRET to a 32-byte random hex key (`openssl rand -hex 16` or 32).",
            ))

    # DRN-006: Remote DB without TLS
    ds = cfg.get("DRONE_DATABASE_DATASOURCE", "").strip()
    if ds and ("://" in ds):
        try:
            parsed = urlparse(ds)
            host = (parsed.hostname or "").lower()
            if parsed.scheme.startswith("postgres") and host and host not in LOCAL_HOSTS:
                qs = parse_qs((parsed.query or "").lower())
                sslmodes = qs.get("sslmode", [])
                if not any(m in {"require", "verify-ca", "verify-full"} for m in sslmodes):
                    findings.append(Finding(
                        "DRN-006", "HIGH", "DRONE_DATABASE_DATASOURCE",
                        f"Remote PostgreSQL datasource ('{host}') does not require TLS.",
                        "Add ?sslmode=verify-full (or sslmode=require) to DRONE_DATABASE_DATASOURCE.",
                    ))
        except ValueError:
            findings.append(Finding(
                "DRN-006", "HIGH", "DRONE_DATABASE_DATASOURCE",
                "DRONE_DATABASE_DATASOURCE is a malformed URL.",
                "Verify the database connection URI syntax.",
            ))

    # DRN-007: TLS verification disabled for SCM / Runner / Webhooks
    for tls_key in ("DRONE_GIT_SKIP_VERIFY", "DRONE_RPC_SKIP_VERIFY", "DRONE_GITEA_SKIP_VERIFY", "DRONE_GITLAB_SKIP_VERIFY", "DRONE_GITHUB_SKIP_VERIFY"):
        if _is_true(cfg.get(tls_key), default=False):
            findings.append(Finding(
                "DRN-007", "HIGH", tls_key,
                f"{tls_key}=true disables TLS certificate verification, enabling MITM interception of code and tokens.",
                f"Set {tls_key}=false and mount your internal CA certificate instead.",
            ))

    # DRN-008: Privileged runner images wildcard or unrestricted
    priv_imgs = cfg.get("DRONE_RUNNER_PRIVILEGED_IMAGES", "").strip()
    if priv_imgs == "*" or "*" in [x.strip() for x in priv_imgs.split(",")]:
        findings.append(Finding(
            "DRN-008", "CRITICAL", "DRONE_RUNNER_PRIVILEGED_IMAGES",
            "DRONE_RUNNER_PRIVILEGED_IMAGES allows wildcard '*', granting root-level host container escape to arbitrary build images.",
            "Restrict DRONE_RUNNER_PRIVILEGED_IMAGES to specific pinned trusted plugin images (or leave empty).",
        ))

    # DRN-009: Debug / Trace logging enabled in production
    if _is_true(cfg.get("DRONE_LOGS_DEBUG"), default=False) or _is_true(cfg.get("DRONE_LOGS_TRACE"), default=False):
        findings.append(Finding(
            "DRN-009", "MEDIUM", "DRONE_LOGS_DEBUG/TRACE",
            "Debug or trace logging is enabled, which may record OAuth tokens, headers, or sensitive webhook payloads.",
            "Set DRONE_LOGS_DEBUG=false and DRONE_LOGS_TRACE=false in production.",
        ))

    # DRN-010: Runner UI exposed without password or weak password
    if _is_true(cfg.get("DRONE_UI_DISABLE"), default=False) is False and "DRONE_UI_USERNAME" in cfg:
        ui_pw = cfg.get("DRONE_UI_PASSWORD", "").strip()
        if not ui_pw or ui_pw.lower() in WEAK_SECRETS or len(ui_pw) < 12:
            findings.append(Finding(
                "DRN-010", "HIGH", "DRONE_UI_PASSWORD",
                "Drone Runner UI is enabled with a weak or missing password.",
                "Set DRONE_UI_DISABLE=true or configure a strong >=16-character DRONE_UI_PASSWORD.",
            ))

    # DRN-011: Static admin token in .env (check strength)
    user_create = cfg.get("DRONE_USER_CREATE", "").strip()
    if user_create and "token:" in user_create:
        m = re.search(r"token:([^,\s]+)", user_create)
        if m and (len(m.group(1)) < 24 or m.group(1).lower() in WEAK_SECRETS):
            findings.append(Finding(
                "DRN-011", "HIGH", "DRONE_USER_CREATE",
                "DRONE_USER_CREATE specifies a weak static API token for a bootstrap admin user.",
                "Use a >=32-char random token or omit static bootstrap tokens after initial setup.",
            ))

    # DRN-012: Runner Docker socket volume mount / high concurrency abuse
    if _is_true(cfg.get("DRONE_RUNNER_NETWORKS_PRIVILEGED"), default=False):
        findings.append(Finding(
            "DRN-012", "MEDIUM", "DRONE_RUNNER_NETWORKS_PRIVILEGED",
            "Privileged runner networking is enabled.",
            "Disable DRONE_RUNNER_NETWORKS_PRIVILEGED unless strictly needed.",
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
    insecure = """
    export DRONE_RPC_SECRET=bea26a2221fd8090ea38720fc445eca6 # official docs example
    DRONE_RPC_PROTO=http
    DRONE_SERVER_PROTO=http
    DRONE_DATABASE_DRIVER=postgres
    DRONE_DATABASE_DATASOURCE="postgres://drone:pw@db.ci.internal:5432/drone?sslmode=disable"
    DRONE_GIT_SKIP_VERIFY=true
    DRONE_RUNNER_PRIVILEGED_IMAGES=*
    DRONE_LOGS_DEBUG=true
    DRONE_UI_USERNAME=admin
    DRONE_UI_PASSWORD=drone
    DRONE_USER_CREATE=username:octocat,admin:true,token:short123
    """
    hardened = """
    DRONE_RPC_SECRET="8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6a7b8c9d0e1f"
    DRONE_RPC_PROTO=https
    DRONE_SERVER_PROTO=https
    DRONE_USER_FILTER=my-org
    DRONE_REGISTRATION_CLOSED=true
    DRONE_DATABASE_DRIVER=postgres
    DRONE_DATABASE_SECRET="f1e2d3c4b5a697887766554433221100ffeeddccbbaa9988"
    DRONE_DATABASE_DATASOURCE="postgres://drone:pw@db.ci.internal:5432/drone?sslmode=verify-full"
    DRONE_GIT_SKIP_VERIFY=false
    DRONE_RUNNER_PRIVILEGED_IMAGES="plugins/docker:20.18"
    DRONE_LOGS_DEBUG=false
    DRONE_UI_DISABLE=true
    """
    edge = """
    DRONE_RPC_SECRET="8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6a7b8c9d0e1f"
    DRONE_USER_FILTER="org-a"
    DRONE_DATABASE_SECRET="f1e2d3c4b5a697887766554433221100ffeeddccbbaa9988"
    DRONE_DATABASE_DATASOURCE="postgres://[::1"
    """
    f_bad = audit_config(parse_env_text(insecure))
    f_good = audit_config(parse_env_text(hardened))
    f_edge = audit_config(parse_env_text(edge))
    bad_ids = {f.rule_id for f in f_bad}
    expected = {"DRN-001", "DRN-002", "DRN-003", "DRN-004", "DRN-005", "DRN-006", "DRN-007", "DRN-008", "DRN-009", "DRN-010", "DRN-011"}
    assert expected.issubset(bad_ids), f"Missing rules: {expected - bad_ids}"
    assert len(f_good) == 0, f"Hardened config had findings: {f_good}"
    assert any(f.rule_id == "DRN-006" for f in f_edge), "Malformed DB URL should trigger DRN-006"
    return True, f"PASS (insecure={len(f_bad)} findings, hardened=0, edge_malformed_handled=1)"


def main() -> int:
    ap = argparse.ArgumentParser(description="Drone CI .env Security Auditor")
    ap.add_argument("config_path", nargs="?", help="Path to Drone CI .env file")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()

    if args.self_test:
        ok, msg = run_self_test()
        print(msg)
        return 0 if ok else 1
    if not args.config_path:
        ap.error("Provide config_path or --self-test")

    findings = audit_config(parse_env_text(Path(args.config_path).read_text(encoding="utf-8")))
    report = summarize(findings)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Drone CI Security Score: {report['security_score']}/100 ({report['total_findings']} findings)")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message}\n  Fix: {f.remediation}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
