#!/usr/bin/env python3
"""Quickwit quickwit.yaml Distributed Search Security & Hardening Auditor."""
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from typing import List, Dict
import yaml

@dataclass
class Finding:
    rule_id: str
    severity: str
    path: str
    message: str
    remediation: str

def audit_quickwit_yaml(content: str) -> Dict:
    findings: List[Finding] = []
    try:
        cfg = yaml.safe_load(content) or {}
    except yaml.YAMLError as exc:
        return {"score": 0, "risk_score": 100, "finding_count": 1, "findings": [asdict(Finding(
            "QW-000", "CRITICAL", "yaml", f"Invalid YAML syntax: {exc}", "Fix YAML syntax."
        ))]}
    if not isinstance(cfg, dict):
        cfg = {}

    # QW-001: Wildcard listen_address without REST TLS
    listen_raw = str(cfg.get("listen_address", "")).strip()
    if listen_raw.startswith("[") and "]" in listen_raw:
        listen_host = listen_raw[1:listen_raw.index("]")]
    elif listen_raw.count(":") == 1:
        listen_host = listen_raw.split(":", 1)[0]
    else:
        listen_host = listen_raw
    listen = listen_host
    rest = cfg.get("rest") or {}
    tls = rest.get("tls") if isinstance(rest, dict) else None
    has_valid_tls = isinstance(tls, dict) and bool(str(tls.get("cert_path", "")).strip()) and bool(str(tls.get("key_path", "")).strip())
    if listen in ("0.0.0.0", "::") and not has_valid_tls:
        findings.append(Finding(
            "QW-001", "HIGH", "listen_address",
            f"Node listens on wildcard '{listen}' without REST TLS configured.",
            "Bind to a private interface or configure rest.tls (cert_path/key_path) and mTLS/auth proxy."
        ))

    # QW-002: Wildcard CORS allow origins
    cors = rest.get("cors_allow_origins") if isinstance(rest, dict) else None
    if (isinstance(cors, str) and cors.strip() == "*") or (isinstance(cors, list) and any(str(x).strip() == "*" for x in cors)):
        findings.append(Finding(
            "QW-002", "HIGH", "rest.cors_allow_origins",
            "Wildcard CORS ('*') permits any web origin to query the Quickwit REST API.",
            "Restrict rest.cors_allow_origins to trusted dashboard origins."
        ))

    # QW-003: Hardcoded credentials or sslmode=disable in metastore_uri
    meta = str(cfg.get("metastore_uri", ""))
    if re.search(r"postgres(ql)?://[^:/@\s]+:[^@\s]+@", meta, re.I):
        findings.append(Finding(
            "QW-003", "CRITICAL", "metastore_uri",
            "Plaintext PostgreSQL credentials embedded in metastore_uri.",
            "Inject metastore URI via QW_METASTORE_URI environment secret or IAM auth."
        ))
    if "sslmode=disable" in meta.lower():
        findings.append(Finding(
            "QW-004", "HIGH", "metastore_uri",
            "PostgreSQL metastore connection disables TLS (sslmode=disable).",
            "Use sslmode=verify-full (or verify-ca) on metastore_uri."
        ))

    # QW-005 / QW-006: Hardcoded S3 keys or plaintext http:// endpoint
    storage = cfg.get("storage") or {}
    s3 = storage.get("s3") if isinstance(storage, dict) else {}
    if isinstance(s3, dict):
        if s3.get("secret_access_key") or s3.get("access_key_id"):
            findings.append(Finding(
                "QW-005", "CRITICAL", "storage.s3",
                "Hardcoded S3 access_key_id/secret_access_key found in quickwit.yaml.",
                "Use IAM instance profiles, IRSA, or AWS_* environment variables."
            ))
        ep = str(s3.get("endpoint", ""))
        if ep.lower().startswith("http://"):
            findings.append(Finding(
                "QW-006", "HIGH", "storage.s3.endpoint",
                f"Plaintext HTTP S3 endpoint configured: '{ep}'.",
                "Use an HTTPS endpoint for S3/MinIO object storage."
            ))

    # QW-007: Ephemeral /tmp index root
    idx_root = str(cfg.get("default_index_root_uri", "")).strip()
    if idx_root in ("/tmp", "file:///tmp") or idx_root.startswith("/tmp/") or idx_root.startswith("file:///tmp/"):
        findings.append(Finding(
            "QW-007", "MEDIUM", "default_index_root_uri",
            f"Index root points to ephemeral /tmp directory ('{idx_root}').",
            "Use durable object storage (s3://, gs://, az://) or a persistent volume."
        ))

    # QW-008: Unauthenticated Jaeger / OTLP ingestion exposed on wildcard
    jaeger = cfg.get("jaeger") or {}
    if isinstance(jaeger, dict) and jaeger.get("enable_endpoint") is True and listen in ("0.0.0.0", "::"):
        findings.append(Finding(
            "QW-008", "MEDIUM", "jaeger.enable_endpoint",
            "Jaeger ingestion endpoint enabled on wildcard listen_address without built-in authentication.",
            "Restrict ingestion to internal network/VPC or place behind an authenticating collector."
        ))

    # QW-009: Default cluster_id in production
    if str(cfg.get("cluster_id", "")).strip() in ("", "quickwit-default-cluster"):
        findings.append(Finding(
            "QW-009", "LOW", "cluster_id",
            "Missing or default cluster_id; risks accidental gossip cluster cross-join.",
            "Set a unique environment-specific cluster_id."
        ))

    weights = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    risk = min(100, sum(weights[f.severity] for f in findings))
    return {
        "score": max(0, 100 - risk),
        "risk_score": risk,
        "finding_count": len(findings),
        "findings": [asdict(f) for f in findings],
    }

def main():
    ap = argparse.ArgumentParser(description="Audit Quickwit quickwit.yaml for security misconfigurations.")
    ap.add_argument("file", help="Path to quickwit.yaml")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    res = audit_quickwit_yaml(open(args.file, encoding="utf-8").read())
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Quickwit Security Score: {res['score']}/100 ({res['finding_count']} findings)")
        for f in res["findings"]:
            print(f"  [{f['severity']}] {f['rule_id']} ({f['path']}): {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)

if __name__ == "__main__":
    main()
