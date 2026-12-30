#!/usr/bin/env python3
"""Zero-dependency Terraform .tfstate Cleartext Secret & Exposure Auditor (P06).

Audits Terraform state v4 JSON files for cleartext cloud credentials, private keys,
sensitive attribute leaks, and unmasked root outputs.
V3: Recursively scans structured outputs.*.value dicts/lists, expands secret patterns
(GitHub fine-grained PAT, DB URIs with embedded passwords, Stripe/Slack tokens, GCP keys),
avoids TFS-002 false positives on public_key/kms_key_arn/key_id/endpoint_url, guards
non-integer state versions, and flags non-empty sensitive_attributes stored in cleartext (TFS-005).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

SECRET_PATTERNS = [
    ("AWS Access Key ID", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("PEM Private Key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("GitHub Classic Token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b")),
    ("GitHub Fine-Grained PAT", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("Database URI with Password", re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp)://[^/\s:@]+:[^/\s@]+@")),
    ("Stripe Live Secret Key", re.compile(r"\bsk_live_[A-Za-z0-9]{20,}\b")),
    ("Slack Token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{16,}\b")),
    ("GCP Private Key ID", re.compile(r'"private_key_id"\s*:\s*"[0-9a-f]{40}"')),
    ("Generic Bearer/JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
]

SENSITIVE_KEYS = {
    "password", "passwd", "secret", "secret_key", "aws_secret_access_key",
    "private_key", "private_key_pem", "client_secret", "api_key", "access_token",
    "refresh_token", "master_password", "db_password", "connection_string",
}

BENIGN_OUTPUT_SUBSTRINGS = (
    "public_key", "kms_key_arn", "kms_key_id", "key_id", "key_arn",
    "key_name", "endpoint_url", "bucket_key", "ssh_public",
)


def walk_dict(obj, path: str = ""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            nxt = f"{path}.{k}" if path else str(k)
            yield nxt, k, v
            yield from walk_dict(v, nxt)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            nxt = f"{path}[{idx}]"
            if isinstance(item, str):
                yield nxt, "", item
            else:
                yield from walk_dict(item, nxt)


def _is_benign_output_name(name: str) -> bool:
    nl = name.lower()
    return any(b in nl for b in BENIGN_OUTPUT_SUBSTRINGS)


def audit_tfstate(state: dict) -> list[dict]:
    findings: list[dict] = []

    def add(rule: str, sev: str, location: str, msg: str) -> None:
        findings.append({"rule": rule, "severity": sev, "location": location, "message": msg})

    # TFS-001: Check state version safely
    ver = state.get("version")
    if not isinstance(ver, int) or isinstance(ver, bool) or ver < 4:
        add("TFS-001", "MEDIUM", "version", f"Invalid or legacy Terraform state version {ver!r}; upgrade to v4.")

    # TFS-002 & TFS-003: Unmarked sensitive root outputs & recursive value scan
    outputs = state.get("outputs") or {}
    if isinstance(outputs, dict):
        for out_name, out_obj in outputs.items():
            if not isinstance(out_obj, dict):
                continue
            val = out_obj.get("value")
            is_sens = bool(out_obj.get("sensitive", False))
            if (
                not _is_benign_output_name(out_name)
                and any(sk in out_name.lower() for sk in ("secret", "password", "passwd", "token", "private_key", "api_key"))
                and not is_sens
            ):
                add("TFS-002", "HIGH", f"outputs.{out_name}", "Output name indicates secret material but 'sensitive' is not true.")
            if isinstance(val, str):
                for label, pat in SECRET_PATTERNS:
                    if pat.search(val):
                        add("TFS-003", "CRITICAL", f"outputs.{out_name}", f"Cleartext {label} exposed in root output.")
            elif isinstance(val, (dict, list)):
                for pth, key, subval in walk_dict(val, f"outputs.{out_name}.value"):
                    if not isinstance(subval, str) or not subval.strip():
                        continue
                    for label, pat in SECRET_PATTERNS:
                        if pat.search(subval):
                            add("TFS-003", "CRITICAL", pth, f"Cleartext {label} exposed in structured root output.")
                    if key.lower() in SENSITIVE_KEYS and len(subval) >= 6 and not is_sens:
                        add("TFS-002", "HIGH", pth, f"Structured output contains sensitive field '{key}' without 'sensitive: true'.")

    # TFS-003, TFS-004, TFS-005: Scan resource instances
    for res in state.get("resources") or []:
        if not isinstance(res, dict):
            continue
        raddr = f"{res.get('type', '?')}.{res.get('name', '?')}"
        for i_idx, inst in enumerate(res.get("instances") or []):
            if not isinstance(inst, dict):
                continue
            attrs = inst.get("attributes") or {}
            sens_paths = inst.get("sensitive_attributes") or []
            if isinstance(sens_paths, list) and len(sens_paths) > 0:
                add(
                    "TFS-005",
                    "MEDIUM",
                    f"{raddr}[{i_idx}].sensitive_attributes",
                    f"Resource declares {len(sens_paths)} sensitive_attributes path(s) stored in cleartext inside .tfstate; ensure remote state encryption & strict IAM.",
                )
            for pth, key, val in walk_dict(attrs, f"{raddr}[{i_idx}].attributes"):
                if not isinstance(val, str) or not val.strip():
                    continue
                for label, pat in SECRET_PATTERNS:
                    if pat.search(val):
                        add("TFS-003", "CRITICAL", pth, f"Cleartext {label} stored in Terraform state.")
                if key.lower() in SENSITIVE_KEYS and len(val) >= 6:
                    add("TFS-004", "HIGH", pth, f"Cleartext sensitive attribute '{key}' stored in state (sensitive_attributes entries: {len(sens_paths)}).")

    return findings


def self_test() -> int:
    leaky = {
        "version": 4,
        "outputs": {
            "db_password": {"value": "Sup3rS3cretDB!", "sensitive": False},
            "app_config": {
                "value": {
                    "dsn": "postgres://admin:S3cretPass!@db.internal:5432/prod",
                    "pat": "github_pat_11ABCDEF0123456789_abcdef0123456789",
                },
                "sensitive": False,
            },
        },
        "resources": [
            {
                "type": "aws_iam_access_key",
                "name": "ci",
                "instances": [
                    {
                        "attributes": {
                            "id": "AKIAIOSFODNN7EXAMPLE",
                            "secret": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                        },
                        "sensitive_attributes": [[{"type": "get_attr", "value": "secret"}]],
                    }
                ],
            }
        ],
    }
    f_bad = audit_tfstate(leaky)
    rules = {x["rule"] for x in f_bad}
    assert {"TFS-002", "TFS-003", "TFS-004", "TFS-005"}.issubset(rules), f"Missing rules: {rules}"
    assert any("Database URI" in x["message"] for x in f_bad), "Missed DB URI in nested output"
    assert any("Fine-Grained PAT" in x["message"] for x in f_bad), "Missed GitHub fine-grained PAT"

    clean = {
        "version": 4,
        "outputs": {
            "vpc_id": {"value": "vpc-12345678", "sensitive": False},
            "kms_key_arn": {"value": "arn:aws:kms:us-east-1:111122223333:key/abcd", "sensitive": False},
            "ssh_public_key": {"value": "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIExample", "sensitive": False},
        },
        "resources": [
            {"type": "aws_vpc", "name": "main", "instances": [{"attributes": {"cidr_block": "10.0.0.0/16"}}]}
        ],
    }
    f_clean = audit_tfstate(clean)
    assert len(f_clean) == 0, f"Unexpected false positives on clean state: {f_clean}"
    print("tfstate_audit self-test: 3/3 PASS (nested outputs, DB URI, fine-grained PAT, TFS-005 caught; benign kms_key_arn/public_key = 0 findings)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Terraform .tfstate Secret Exposure Auditor")
    ap.add_argument("file", nargs="?", help="Path to terraform.tfstate JSON")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.error("Provide a .tfstate JSON path or --self-test")
    state = json.loads(Path(args.file).read_text(encoding="utf-8"))
    res = audit_tfstate(state)
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    return 1 if any(x["severity"] in ("HIGH", "CRITICAL") for x in res) else 0


if __name__ == "__main__":
    raise SystemExit(main())
