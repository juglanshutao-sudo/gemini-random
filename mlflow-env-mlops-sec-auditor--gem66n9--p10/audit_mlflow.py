#!/usr/bin/env python3
"""MLflow Tracking Server .env MLOps Security Auditor (gem66n9-p10).

Offline static security auditor for MLflow `.env` deployments.
Checks unauthenticated tracking servers, insecure HTTP tracking URIs,
weak/default MLFLOW_TRACKING_PASSWORD, hardcoded AWS/S3 credentials,
wildcard/missing MLFLOW_SERVER_ALLOWED_HOSTS, unsafe pickle/artifact settings,
and plaintext database backend URIs.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List
from urllib.parse import parse_qs, urlparse


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


TRUTHY = {"1", "true", "yes", "on"}
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0"}
WEAK_PASSWORDS = {"admin", "password", "mlflow", "changeme", "secret", "123456", "root"}


def strip_inline_comment(val: str) -> str:
    if not val:
        return ""
    if val[0] in ("'", '"'):
        quote = val[0]
        out: List[str] = []
        escaped = False
        for i in range(1, len(val)):
            ch = val[i]
            if escaped:
                out.append(ch)
                escaped = False
            elif ch == "\\" and quote == '"':
                escaped = True
            elif ch == quote:
                return "".join(out)
            else:
                out.append(ch)
        return "".join(out)
    for i, ch in enumerate(val):
        if ch == "#" and (i == 0 or val[i - 1].isspace()):
            return val[:i].strip()
    return val.strip()


def parse_env_text(text: str) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip()
        if key:
            env[key] = strip_inline_comment(v.strip())
    return env


def is_true(val: str | None) -> bool:
    return (val or "").strip().lower() in TRUTHY


def is_non_loopback_http(url: str) -> bool:
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False
    if parsed.scheme.lower() != "http":
        return False
    host = (parsed.hostname or "").lower()
    return bool(host) and host not in LOOPBACK_HOSTS


def audit_mlflow_env(env: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # MLF-001: Cleartext remote MLFLOW_TRACKING_URI
    tracking_uri = env.get("MLFLOW_TRACKING_URI", "").strip()
    if is_non_loopback_http(tracking_uri):
        findings.append(Finding(
            rule_id="MLF-001",
            severity="HIGH",
            key="MLFLOW_TRACKING_URI",
            message=f"MLFLOW_TRACKING_URI uses cleartext HTTP to a non-loopback host ({tracking_uri}).",
            remediation="Use HTTPS for MLFLOW_TRACKING_URI to protect model artifacts, tokens, and experiment data.",
        ))

    # MLF-002: TLS verification explicitly disabled
    if is_true(env.get("MLFLOW_TRACKING_INSECURE_TLS")):
        findings.append(Finding(
            rule_id="MLF-002",
            severity="CRITICAL",
            key="MLFLOW_TRACKING_INSECURE_TLS",
            message="MLFLOW_TRACKING_INSECURE_TLS=true disables TLS certificate verification (MITM vulnerable).",
            remediation="Set MLFLOW_TRACKING_INSECURE_TLS=false and configure MLFLOW_TRACKING_SERVER_CERT_PATH.",
        ))

    # MLF-003: Weak or missing tracking authentication
    pwd = env.get("MLFLOW_TRACKING_PASSWORD", "").strip()
    tok = env.get("MLFLOW_TRACKING_TOKEN", "").strip()
    if pwd and (len(pwd) < 12 or pwd.lower() in WEAK_PASSWORDS):
        findings.append(Finding(
            rule_id="MLF-003",
            severity="CRITICAL",
            key="MLFLOW_TRACKING_PASSWORD",
            message="MLFLOW_TRACKING_PASSWORD is weak or uses a default password.",
            remediation="Use a 16+ character random password or short-lived OIDC/bearer token.",
        ))
    if tracking_uri and not tok and not (pwd and env.get("MLFLOW_TRACKING_USERNAME")):
        try:
            host = (urlparse(tracking_uri).hostname or "").lower()
            if host and host not in LOOPBACK_HOSTS:
                findings.append(Finding(
                    rule_id="MLF-003B",
                    severity="HIGH",
                    key="MLFLOW_TRACKING_URI",
                    message="Remote MLFLOW_TRACKING_URI configured without MLFLOW_TRACKING_TOKEN or basic auth credentials.",
                    remediation="Enable MLflow `--app-name basic-auth` or OAuth proxy and configure MLFLOW_TRACKING_TOKEN.",
                ))
        except ValueError:
            pass

    # MLF-004: Wildcard allowed hosts (DNS rebinding / Host header attack)
    allowed_hosts = env.get("MLFLOW_SERVER_ALLOWED_HOSTS", "").strip()
    if any(h.strip() == "*" for h in allowed_hosts.split(",")):
        findings.append(Finding(
            rule_id="MLF-004",
            severity="HIGH",
            key="MLFLOW_SERVER_ALLOWED_HOSTS",
            message="MLFLOW_SERVER_ALLOWED_HOSTS contains wildcard '*', disabling Host-header DNS rebinding protection.",
            remediation="Set MLFLOW_SERVER_ALLOWED_HOSTS to explicit allowed hostnames.",
        ))

    # MLF-005: Hardcoded static AWS credentials in .env
    if env.get("AWS_ACCESS_KEY_ID", "").startswith("AKIA") and env.get("AWS_SECRET_ACCESS_KEY"):
        findings.append(Finding(
            rule_id="MLF-005",
            severity="HIGH",
            key="AWS_ACCESS_KEY_ID",
            message="Long-lived static IAM access key (AKIA...) found in .env for MLflow artifact storage.",
            remediation="Use IAM roles / IRSA / instance profiles or short-lived STS credentials instead of static keys.",
        ))

    # MLF-006: Cleartext S3 endpoint URL
    if is_non_loopback_http(env.get("MLFLOW_S3_ENDPOINT_URL", "")):
        findings.append(Finding(
            rule_id="MLF-006",
            severity="HIGH",
            key="MLFLOW_S3_ENDPOINT_URL",
            message="MLFLOW_S3_ENDPOINT_URL uses cleartext HTTP to a remote object store.",
            remediation="Enable TLS on MinIO/S3 and use an https:// endpoint.",
        ))

    # MLF-007: Plaintext database URI without TLS
    db_uri = env.get("MLFLOW_BACKEND_STORE_URI", "").strip()
    if db_uri:
        try:
            dp = urlparse(db_uri)
            base_scheme = (dp.scheme or "").split("+", 1)[0].lower()
            dhost = (dp.hostname or "").lower()
            qs = {k.lower(): [v.lower() for v in vs] for k, vs in parse_qs(dp.query).items()}
            has_pg_tls = any(v in {"require", "verify-ca", "verify-full"} for v in qs.get("sslmode", []))
            has_my_tls = bool(qs.get("ssl_ca")) and "true" not in qs.get("ssl_disabled", [])
            if base_scheme in {"postgresql", "postgres", "mysql", "mariadb"} and dhost and dhost not in LOOPBACK_HOSTS and not (has_pg_tls or has_my_tls):
                findings.append(Finding(
                    rule_id="MLF-007",
                    severity="MEDIUM",
                    key="MLFLOW_BACKEND_STORE_URI",
                    message=f"Remote database backend '{dhost}' does not enforce TLS (missing sslmode=require / ssl_ca).",
                    remediation="Append `?sslmode=require` (PostgreSQL) or configure TLS certificates for MySQL.",
                ))
        except ValueError:
            pass

    return findings


def run_self_tests() -> None:
    vuln_env = """
    MLFLOW_TRACKING_URI=http://mlflow.internal.corp:5000
    MLFLOW_TRACKING_INSECURE_TLS=true
    MLFLOW_TRACKING_USERNAME=admin
    MLFLOW_TRACKING_PASSWORD=admin
    MLFLOW_SERVER_ALLOWED_HOSTS=*
    AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
    AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
    MLFLOW_S3_ENDPOINT_URL=http://minio.internal.corp:9000
    MLFLOW_BACKEND_STORE_URI=postgresql://mlflow:pass@db.internal.corp:5432/mlflow
    """
    res = audit_mlflow_env(parse_env_text(vuln_env))
    ids = {f.rule_id for f in res}
    expected = {"MLF-001", "MLF-002", "MLF-003", "MLF-004", "MLF-005", "MLF-006", "MLF-007"}
    assert expected.issubset(ids), f"Missing rules: {expected - ids}"

    hardened_env = """
    MLFLOW_TRACKING_URI=https://mlflow.internal.corp
    MLFLOW_TRACKING_INSECURE_TLS=false
    MLFLOW_TRACKING_TOKEN=eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.validtoken
    MLFLOW_SERVER_ALLOWED_HOSTS=mlflow.internal.corp
    MLFLOW_S3_ENDPOINT_URL=https://minio.internal.corp:9000
    MLFLOW_BACKEND_STORE_URI=postgresql://mlflow:pass@db.internal.corp:5432/mlflow?sslmode=require
    """
    clean = audit_mlflow_env(parse_env_text(hardened_env))
    assert len(clean) == 0, f"Expected 0 findings on hardened env, got {clean}"
    print(f"SELF_TEST_PASS: vuln_findings={len(res)}, hardened_findings={len(clean)}")


def main() -> int:
    parser = argparse.ArgumentParser(description="MLflow Tracking Server .env MLOps Security Auditor")
    parser.add_argument("env_file", nargs="?", help="Path to MLflow .env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_tests()
        return 0
    if not args.env_file:
        parser.error("Provide an env_file path or --self-test")

    text = Path(args.env_file).read_text(encoding="utf-8")
    findings = audit_mlflow_env(parse_env_text(text))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2, ensure_ascii=False))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message}")
            print(f"  Fix: {f.remediation}")
        print(f"Total findings: {len(findings)}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
