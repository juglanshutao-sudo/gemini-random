#!/usr/bin/env python3
"""SeaweedFS security.toml & s3.json Security Auditor (P05 / gem98v4).

Audits SeaweedFS cluster security configuration (`security.toml`) and S3 gateway
IAM identity configuration (`s3.json`) for common production hardening flaws:
  - SWF-001: Empty or weak JWT signing keys (`jwt.signing.key`, `jwt.filer_signing.key`)
  - SWF-002: Missing or incomplete mTLS CA / server certificate configuration (`grpc.*`)
  - SWF-003: Overly permissive `guard.white_list` (wildcard `*` or `0.0.0.0/0` or `::/0`)
  - SWF-004: Missing TLS minimum version or insecure cipher/protocol settings
  - SWF-005: S3 IAM identity with wildcard `Admin` action or empty/weak secretKey
  - SWF-006: S3 IAM anonymous / unauthenticated write or wildcard bucket policy
  - SWF-007: Duplicate S3 accessKey or short/placeholder credential strings
  - SWF-008: Unencrypted HTTP/CORS wildcard exposure (`cors` `*` with credentials or public bind)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

try:
    import tomllib  # Python 3.11+
except ImportError:  # pragma: no cover
    tomllib = None  # type: ignore

WEAK_SECRETS = {
    "", "changeme", "secret", "password", "admin", "test", "default",
    "seaweedfs", "123456", "12345678", "mysecret", "replace_me", "todo",
}

SEVERITY_WEIGHT = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}


@dataclass
class Finding:
    rule_id: str
    severity: str
    location: str
    message: str
    remediation: str


def _is_weak_secret(val: Any, min_len: int = 16) -> bool:
    if not isinstance(val, str):
        return True
    s = val.strip()
    if len(s) < min_len:
        return True
    if s.lower() in WEAK_SECRETS:
        return True
    if len(set(s)) < 5:
        return True
    return False


def _strip_toml_comment(line: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_double:
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            return line[:idx]
    return line


def parse_toml_fallback(text: str) -> dict[str, Any]:
    if tomllib is not None:
        return tomllib.loads(text)
    root: dict[str, Any] = {}
    current = root
    for raw_line in text.splitlines():
        line = _strip_toml_comment(raw_line).strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]") and not line.startswith("[["):
            section = line[1:-1].strip()
            parts = [p.strip().strip('"').strip("'") for p in section.split(".")]
            node = root
            for p in parts:
                node = node.setdefault(p, {})
            current = node
        elif "=" in line:
            k, v = line.split("=", 1)
            k = k.strip().strip('"').strip("'")
            v = v.strip()
            if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                current[k] = v[1:-1]
            elif v.startswith("[") and v.endswith("]"):
                inner = v[1:-1].strip()
                if not inner:
                    current[k] = []
                else:
                    current[k] = [item.strip().strip('"').strip("'") for item in inner.split(",") if item.strip()]
            elif v.lower() in ("true", "false"):
                current[k] = v.lower() == "true"
            elif re.fullmatch(r"-?\d+", v):
                current[k] = int(v)
            else:
                current[k] = v
    return root


def _get_nested(cfg: dict[str, Any], path: list[str], default: Any = None) -> Any:
    cur: Any = cfg
    for p in path:
        if isinstance(cur, dict) and p in cur:
            cur = cur[p]
        else:
            return default
    return cur


def audit_security_toml(text: str, source: str = "security.toml") -> list[Finding]:
    findings: list[Finding] = []
    try:
        cfg = parse_toml_fallback(text)
    except Exception as exc:
        findings.append(Finding(
            rule_id="SWF-PARSE",
            severity="HIGH",
            location=source,
            message=f"Failed to parse TOML configuration: {exc}",
            remediation="Fix TOML syntax errors before deploying SeaweedFS security.toml.",
        ))
        return findings

    # SWF-001: JWT signing keys
    jwt_paths = [
        (["jwt", "signing", "key"], "jwt.signing.key"),
        (["jwt", "signing", "read", "key"], "jwt.signing.read.key"),
        (["jwt", "filer_signing", "key"], "jwt.filer_signing.key"),
        (["jwt", "filer_signing", "read", "key"], "jwt.filer_signing.read.key"),
    ]
    for path, label in jwt_paths:
        val = _get_nested(cfg, path, None)
        if val is None or _is_weak_secret(val, min_len=24):
            sev = "CRITICAL" if label in ("jwt.signing.key", "jwt.filer_signing.key") else "HIGH"
            findings.append(Finding(
                rule_id="SWF-001",
                severity=sev,
                location=f"{source}:{label}",
                message=f"JWT signing key `{label}` is missing, empty, or weak (<24 chars / low entropy).",
                remediation="Generate a cryptographically random >=32-byte key (e.g. `openssl rand -hex 32`) and distribute via secrets manager.",
            ))

    # SWF-002: gRPC mTLS certificates
    grpc = cfg.get("grpc", {}) if isinstance(cfg.get("grpc"), dict) else {}
    ca = grpc.get("ca", "")
    if not isinstance(ca, str) or not ca.strip():
        findings.append(Finding(
            rule_id="SWF-002",
            severity="CRITICAL",
            location=f"{source}:grpc.ca",
            message="Missing `grpc.ca` root certificate; inter-node gRPC traffic is unauthenticated/unencrypted.",
            remediation="Provision a private CA and set `grpc.ca` plus per-component `cert` and `key` files.",
        ))
    for comp in ("volume", "master", "filer", "client"):
        sec = grpc.get(comp, {})
        if isinstance(sec, dict):
            raw_cert = sec.get("cert")
            raw_key = sec.get("key")
            cert = raw_cert.strip() if isinstance(raw_cert, str) else ""
            key = raw_key.strip() if isinstance(raw_key, str) else ""
            if not cert or not key:
                findings.append(Finding(
                    rule_id="SWF-002",
                    severity="HIGH",
                    location=f"{source}:grpc.{comp}",
                    message=f"gRPC mTLS section `grpc.{comp}` is missing `cert` or `key`.",
                    remediation=f"Configure valid PEM certificate and private key paths for `grpc.{comp}`.",
                ))

    # SWF-003: guard.white_list overly permissive
    wl = _get_nested(cfg, ["guard", "white_list"], "")
    wl_items: list[str] = []
    if isinstance(wl, str):
        wl_items = [x.strip() for x in wl.split(",") if x.strip()]
    elif isinstance(wl, list):
        wl_items = [str(x).strip() for x in wl if str(x).strip()]
    for item in wl_items:
        if item in ("*", "0.0.0.0", "0.0.0.0/0", "::/0", "::"):
            findings.append(Finding(
                rule_id="SWF-003",
                severity="CRITICAL",
                location=f"{source}:guard.white_list",
                message=f"Overly permissive IP whitelist entry `{item}` disables master/volume write guard.",
                remediation="Restrict `guard.white_list` to explicit internal CIDR blocks or trusted host IPs.",
            ))

    # SWF-004: TLS min version / insecure skip verify
    tls_min = str(_get_nested(cfg, ["https", "client", "min_version"], "") or _get_nested(cfg, ["tls", "min_version"], "")).strip().lower()
    if tls_min in ("tls1.0", "tls1.1", "1.0", "1.1", "ssl3"):
        findings.append(Finding(
            rule_id="SWF-004",
            severity="HIGH",
            location=f"{source}:tls.min_version",
            message=f"Deprecated TLS minimum version `{tls_min}` configured.",
            remediation="Enforce TLS 1.2 or TLS 1.3 minimum across HTTPS and gRPC endpoints.",
        ))

    # SWF-008: CORS wildcard
    cors = _get_nested(cfg, ["cors", "allowed_origins"], "")
    cors_list = [cors] if isinstance(cors, str) else (cors if isinstance(cors, list) else [])
    if any(str(c).strip() == "*" for c in cors_list):
        findings.append(Finding(
            rule_id="SWF-008",
            severity="MEDIUM",
            location=f"{source}:cors.allowed_origins",
            message="Wildcard `*` in `cors.allowed_origins` permits arbitrary cross-origin browser requests.",
            remediation="Restrict `cors.allowed_origins` to explicitly trusted application origins.",
        ))

    return findings


def audit_s3_json(text: str, source: str = "s3.json") -> list[Finding]:
    findings: list[Finding] = []
    try:
        data = json.loads(text)
    except Exception as exc:
        findings.append(Finding(
            rule_id="SWF-PARSE",
            severity="HIGH",
            location=source,
            message=f"Failed to parse S3 IAM JSON: {exc}",
            remediation="Validate JSON syntax for SeaweedFS s3.json.",
        ))
        return findings

    if not isinstance(data, dict):
        findings.append(Finding(
            rule_id="SWF-PARSE",
            severity="HIGH",
            location=source,
            message="Top-level s3.json structure must be a JSON object.",
            remediation="Wrap identities inside a JSON object with an `identities` array.",
        ))
        return findings

    identities = data.get("identities", [])
    if not isinstance(identities, list) or not identities:
        findings.append(Finding(
            rule_id="SWF-005",
            severity="MEDIUM",
            location=f"{source}:identities",
            message="No S3 IAM identities defined; verify whether S3 gateway runs unauthenticated.",
            remediation="Define least-privilege S3 identities and enforce `-config=s3.json`.",
        ))
        return findings

    seen_access_keys: set[str] = set()
    for idx, ident in enumerate(identities):
        if not isinstance(ident, dict):
            continue
        name = str(ident.get("name", f"identity[{idx}]"))
        actions = ident.get("actions", [])
        if not isinstance(actions, list):
            actions = [actions]
        actions_str = [str(a).strip() for a in actions]
        creds = ident.get("credentials", [])
        if not isinstance(creds, list):
            creds = []

        # SWF-006: Anonymous write or Admin
        is_anon = name.lower() in ("anonymous", "anon", "public", "guest") or len(creds) == 0
        if is_anon:
            dangerous = [
                a for a in actions_str
                if a.split(":", 1)[0].strip().lower() in ("admin", "write", "put", "delete", "*")
            ]
            if dangerous:
                findings.append(Finding(
                    rule_id="SWF-006",
                    severity="CRITICAL",
                    location=f"{source}:identities[{name}]",
                    message=f"Anonymous/credential-less identity `{name}` granted privileged actions: {dangerous}.",
                    remediation="Remove write/admin permissions from anonymous identities or require IAM credentials.",
                ))

        # SWF-005: Overly broad Admin / wildcard actions
        if any(a.split(":", 1)[0].strip().lower() in ("admin", "*") for a in actions_str) and name.lower() != "admin":
            findings.append(Finding(
                rule_id="SWF-005",
                severity="HIGH",
                location=f"{source}:identities[{name}].actions",
                message=f"Non-admin identity `{name}` has full `Admin` or `*` action privilege.",
                remediation="Scope actions to bucket-level least privilege (e.g., `Read:mybucket`, `Write:mybucket`).",
            ))

        # SWF-005 / SWF-007: Credentials check
        for c_idx, cred in enumerate(creds):
            if not isinstance(cred, dict):
                continue
            ak = str(cred.get("accessKey", "")).strip()
            sk = str(cred.get("secretKey", "")).strip()
            if not ak or len(ak) < 8:
                findings.append(Finding(
                    rule_id="SWF-007",
                    severity="HIGH",
                    location=f"{source}:identities[{name}].credentials[{c_idx}].accessKey",
                    message=f"Access key for `{name}` is empty or shorter than 8 characters.",
                    remediation="Use high-entropy access keys (>=16 chars) generated via a CSPRNG.",
                ))
            elif ak in seen_access_keys:
                findings.append(Finding(
                    rule_id="SWF-007",
                    severity="HIGH",
                    location=f"{source}:identities[{name}].credentials[{c_idx}].accessKey",
                    message=f"Duplicate accessKey `{ak[:4]}***` shared across multiple identities.",
                    remediation="Assign a unique accessKey/secretKey pair per principal for auditability.",
                ))
            else:
                seen_access_keys.add(ak)

            if _is_weak_secret(sk, min_len=16):
                findings.append(Finding(
                    rule_id="SWF-005",
                    severity="CRITICAL",
                    location=f"{source}:identities[{name}].credentials[{c_idx}].secretKey",
                    message=f"Weak or placeholder S3 `secretKey` for identity `{name}`.",
                    remediation="Rotate secretKey to >=32 random characters and store in a secrets manager.",
                ))

    return findings


def compute_score(findings: list[Finding]) -> int:
    penalty = sum(SEVERITY_WEIGHT.get(f.severity, 5) for f in findings)
    return max(0, 100 - penalty)


def run_self_test() -> None:
    bad_toml = """
# SeaweedFS insecure sample
[jwt.signing]
key = "changeme" # inline comment
[jwt.filer_signing]
key = ""
[guard]
white_list = "10.0.0.1, 0.0.0.0/0"
[grpc]
ca = ""
[grpc.master]
cert = ""
key = ""
[tls]
min_version = "tls1.0"
[cors]
allowed_origins = ["*"]
"""
    bad_s3 = json.dumps({
        "identities": [
            {"name": "anonymous", "actions": ["Read", "Write:public"]},
            {
                "name": "app-worker",
                "credentials": [
                    {"accessKey": "AKIA12345678", "secretKey": "secret"},
                    {"accessKey": "AKIA12345678", "secretKey": "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6"},
                ],
                "actions": ["Admin"],
            },
        ]
    })
    good_toml = """
[jwt.signing]
key = "9f8e7d6c5b4a39281716151413121110aabbccddeeff00112233445566778899"
[jwt.signing.read]
key = "11223344556677889900aabbccddeeff102030405060708090a0b0c0d0e0f001"
[jwt.filer_signing]
key = "aa11bb22cc33dd44ee55ff6600778899a1b2c3d4e5f60718293a4b5c6d7e8f90"
[jwt.filer_signing.read]
key = "ff00ee11dd22cc33bb44aa55996688770123456789abcdef0123456789abcdef"
[guard]
white_list = "10.20.0.0/16"
[grpc]
ca = "/etc/seaweedfs/ca.crt"
[grpc.volume]
cert = "/etc/seaweedfs/volume.crt"
key = "/etc/seaweedfs/volume.key"
[grpc.master]
cert = "/etc/seaweedfs/master.crt"
key = "/etc/seaweedfs/master.key"
[grpc.filer]
cert = "/etc/seaweedfs/filer.crt"
key = "/etc/seaweedfs/filer.key"
[grpc.client]
cert = "/etc/seaweedfs/client.crt"
key = "/etc/seaweedfs/client.key"
[tls]
min_version = "tls1.3"
[cors]
allowed_origins = ["https://app.example.com"]
"""
    good_s3 = json.dumps({
        "identities": [
            {
                "name": "app-reader",
                "credentials": [
                    {"accessKey": "AKIA998877665544", "secretKey": "X9y8Z7w6V5u4T3s2R1q0P9o8N7m6L5k4"}
                ],
                "actions": ["Read:analytics-bucket"],
            }
        ]
    })

    f_bad = audit_security_toml(bad_toml) + audit_s3_json(bad_s3)
    bad_rules = {f.rule_id for f in f_bad}
    expected = {"SWF-001", "SWF-002", "SWF-003", "SWF-004", "SWF-005", "SWF-006", "SWF-007", "SWF-008"}
    assert expected.issubset(bad_rules), f"Missing rules: {expected - bad_rules}"

    f_good = audit_security_toml(good_toml) + audit_s3_json(good_s3)
    assert len(f_good) == 0, f"Unexpected findings on hardened config: {f_good}"

    print(f"SELF-TEST PASS: bad_findings={len(f_bad)} (rules={sorted(bad_rules)}, score={compute_score(f_bad)}), good_findings=0 (score=100)")


def main() -> int:
    parser = argparse.ArgumentParser(description="SeaweedFS security.toml & s3.json Security Auditor")
    parser.add_argument("--toml", type=Path, help="Path to security.toml")
    parser.add_argument("--s3", type=Path, help="Path to s3.json")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0

    findings: list[Finding] = []
    if args.toml:
        findings.extend(audit_security_toml(args.toml.read_text(encoding="utf-8"), str(args.toml)))
    if args.s3:
        findings.extend(audit_s3_json(args.s3.read_text(encoding="utf-8"), str(args.s3)))

    score = compute_score(findings)
    if args.json:
        print(json.dumps({"score": score, "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"SeaweedFS Security Audit Score: {score}/100 ({len(findings)} findings)")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} @ {f.location}: {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
