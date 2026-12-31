#!/usr/bin/env python3
"""Garage Distributed S3 Object Storage garage.toml Security & Resilience Auditor."""

import argparse
import ipaddress
import json
import re
import sys
import tomllib
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, List


@dataclass
class Finding:
    rule_id: str
    severity: str
    path: str
    message: str
    remediation: str


HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")
PLACEHOLDER_RE = re.compile(r"(changeme|secret|example|test|00000000|deadbeef|123456)", re.I)


def _get(cfg: dict, dotted: str, default: Any = None) -> Any:
    cur: Any = cfg
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return default
    return cur


def _is_wildcard(addr: Any) -> bool:
    s = str(addr or "").strip()
    if not s:
        return False
    if s.startswith("["):
        end = s.find("]")
        host = s[1:end] if end != -1 else s
    elif s.count(":") == 1:
        host = s.split(":", 1)[0]
    elif s.startswith(":::"):
        host = "::"
    else:
        host = s
    if host in {"", "*"}:
        return True
    try:
        return ipaddress.ip_address(host).is_unspecified
    except ValueError:
        return False


def audit_garage(cfg: dict) -> List[Finding]:
    findings: List[Finding] = []

    # 1. RPC secret missing, not 32-byte hex, or placeholder
    rpc_secret = str(cfg.get("rpc_secret", "")).strip()
    if not rpc_secret or not HEX64_RE.match(rpc_secret) or PLACEHOLDER_RE.search(rpc_secret) or len(set(rpc_secret.lower())) < 8:
        findings.append(Finding(
            "GRG-001", "CRITICAL", "rpc_secret",
            "rpc_secret is missing, weak, placeholder, or not a 64-hex-char (32-byte) key.",
            "Generate a 32-byte random hex key via `openssl rand -hex 32`."
        ))

    # 2. RPC bind address exposed on wildcard without public/VPN isolation warning
    rpc_bind = cfg.get("rpc_bind_addr", "")
    if _is_wildcard(rpc_bind):
        findings.append(Finding(
            "GRG-002", "HIGH", "rpc_bind_addr",
            f"Inter-node RPC listener ({rpc_bind}) binds to all interfaces.",
            "Bind rpc_bind_addr to a private VLAN/WireGuard interface IP rather than 0.0.0.0/[::]."
        ))

    # 3. Replication factor < 2 (single point of failure)
    rf = cfg.get("replication_factor", cfg.get("replication_mode"))
    if rf in {1, "1", "none"} or (isinstance(rf, int) and rf < 2):
        findings.append(Finding(
            "GRG-003", "HIGH", "replication_factor",
            f"Replication factor '{rf}' provides no fault tolerance against node loss.",
            "Set replication_factor = 3 (or at least 2) for production durability."
        ))

    # 4. Admin API bound to wildcard
    admin_bind = _get(cfg, "admin.api_bind_addr")
    if admin_bind and _is_wildcard(admin_bind):
        findings.append(Finding(
            "GRG-004", "CRITICAL", "admin.api_bind_addr",
            f"Garage Admin API is bound to wildcard address ({admin_bind}).",
            "Bind admin.api_bind_addr to 127.0.0.1:3903 or an internal management IP."
        ))

    # 5. Admin token missing or weak when admin block enabled
    if isinstance(cfg.get("admin"), dict):
        admin_tok = str(_get(cfg, "admin.admin_token", "")).strip()
        if len(admin_tok) < 24 or PLACEHOLDER_RE.search(admin_tok):
            findings.append(Finding(
                "GRG-005", "CRITICAL", "admin.admin_token",
                "Admin API token is missing, placeholder, or shorter than 24 characters.",
                "Generate a strong random token (`openssl rand -base64 32`) for admin.admin_token."
            ))
        metrics_tok = str(_get(cfg, "admin.metrics_token", "")).strip()
        if not metrics_tok or len(metrics_tok) < 16 or PLACEHOLDER_RE.search(metrics_tok):
            findings.append(Finding(
                "GRG-006", "MEDIUM", "admin.metrics_token",
                "Metrics endpoint token is missing or weak.",
                "Set a strong admin.metrics_token so Prometheus scrapes require authentication."
            ))

    # 6. S3 API bound to wildcard directly (Garage does not terminate TLS natively)
    s3_bind = _get(cfg, "s3_api.api_bind_addr")
    if s3_bind and _is_wildcard(s3_bind):
        findings.append(Finding(
            "GRG-007", "HIGH", "s3_api.api_bind_addr",
            f"Plaintext S3 API is bound to all interfaces ({s3_bind}); Garage expects a TLS reverse proxy.",
            "Bind s3_api.api_bind_addr to 127.0.0.1:3900 behind a TLS-terminating reverse proxy."
        ))

    # 7. allow_world_readable_secrets enabled
    if cfg.get("allow_world_readable_secrets") is True:
        findings.append(Finding(
            "GRG-008", "HIGH", "allow_world_readable_secrets",
            "allow_world_readable_secrets = true bypasses file permission safety checks.",
            "Remove allow_world_readable_secrets and chmod 600 garage.toml."
        ))

    # 8. Durability fsync disabled
    if cfg.get("metadata_fsync") is False or cfg.get("data_fsync") is False:
        findings.append(Finding(
            "GRG-009", "MEDIUM", "metadata_fsync / data_fsync",
            "Disabling metadata_fsync or data_fsync risks silent data corruption on power loss.",
            "Keep metadata_fsync = true and data_fsync = true unless backed by battery-backed NVRAM."
        ))

    # 9. Deprecated sled engine instead of lmdb
    db_engine = str(cfg.get("db_engine", "lmdb")).lower()
    if db_engine == "sled":
        findings.append(Finding(
            "GRG-010", "MEDIUM", "db_engine",
            "Legacy 'sled' metadata engine has known corruption and space-amplification risks.",
            "Migrate db_engine to 'lmdb' or 'sqlite' as recommended by Garage v1+."
        ))

    return findings


def score_findings(findings: List[Finding]) -> int:
    weights = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    return max(0, 100 - sum(weights.get(f.severity, 5) for f in findings))


def run_self_test() -> None:
    insecure = """
metadata_dir = "/var/lib/garage/meta"
data_dir = "/var/lib/garage/data"
db_engine = "sled"
replication_factor = 1
rpc_bind_addr = "0.0.0.0:3901"
rpc_secret = "deadbeef"
allow_world_readable_secrets = true
metadata_fsync = false

[s3_api]
s3_region = "garage"
api_bind_addr = "0.0.0.0:3900"

[admin]
api_bind_addr = "[::]:3903"
admin_token = "changeme"
metrics_token = "short"
"""
    hardened = """
metadata_dir = "/var/lib/garage/meta"
data_dir = "/var/lib/garage/data"
db_engine = "lmdb"
replication_factor = 3
rpc_bind_addr = "10.10.0.12:3901"
rpc_secret = "4f8a2c91e7b305d612489fa3c7e01b4289a6d3f5c102e4b7a9836c51d2e4f709"
metadata_fsync = true
data_fsync = true

[s3_api]
s3_region = "eu-west-1"
api_bind_addr = "127.0.0.1:3900"

[admin]
api_bind_addr = "127.0.0.1:3903"
admin_token = "Xy9Kp2Lm4Nq7Rs1Tv5Wx8Zb3Cd6Fg0Hj"
metrics_token = "Mn4Pq8Rs2Tu6Vw9Xy1Za"
"""
    f_bad = audit_garage(tomllib.loads(insecure))
    f_good = audit_garage(tomllib.loads(hardened))
    assert len(f_bad) == 10, f"Expected 10 findings, got {len(f_bad)}: {[f.rule_id for f in f_bad]}"
    assert len(f_good) == 0, f"Expected 0 findings, got {f_good}"
    assert not _is_wildcard("10.0.0.0:3900") and _is_wildcard("[::0]:3900") and _is_wildcard(":3900")
    assert any(f.rule_id == "GRG-001" for f in audit_garage({"rpc_secret": "a" * 64}))
    print(f"SELF-TEST PASS: insecure={len(f_bad)} findings (score={score_findings(f_bad)}), hardened={len(f_good)} findings (score={score_findings(f_good)})")


def main() -> int:
    ap = argparse.ArgumentParser(description="Garage S3 garage.toml security auditor")
    ap.add_argument("config", nargs="?", help="Path to garage.toml")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.config:
        ap.error("Provide a garage.toml path or --self-test")
    try:
        cfg = tomllib.loads(Path(args.config).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        print(f"Error loading {args.config}: {exc}", file=sys.stderr)
        return 2
    findings = audit_garage(cfg)
    score = score_findings(findings)
    if args.json:
        print(json.dumps({"score": score, "findings": [asdict(f) for f in findings]}, indent=2, ensure_ascii=False))
    else:
        print(f"Garage Security Score: {score}/100 ({len(findings)} findings)")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.path}): {f.message} -> {f.remediation}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
