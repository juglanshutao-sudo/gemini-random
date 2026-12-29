#!/usr/bin/env python3
"""Terraform HCL IAM Blast-Radius, Public Ingress & Encryption Linter CLI."""
from __future__ import annotations
import argparse
import json
import pathlib
import re
from typing import Any


WILDCARD_ONLY_ACTIONS = {
    "logs:ListLogDeliveries",
    "logs:CreateLogDelivery",
    "ec2:DescribeInstances",
    "ec2:DescribeRegions",
    "s3:ListAllMyBuckets",
}

BLOCK_RE = re.compile(r'^(resource|data)\s+"([^"]+)"\s+"([^"]+)"\s*\{', re.MULTILINE)


def _extract_blocks(text: str) -> list[tuple[str, str, str, int, str]]:
    blocks = []
    for m in BLOCK_RE.finditer(text):
        kind, rtype, rname = m.group(1), m.group(2), m.group(3)
        line = text[:m.start()].count("\n") + 1
        depth = 0
        end = m.end() - 1
        for i in range(m.end() - 1, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        blocks.append((kind, rtype, rname, line, text[m.start():end]))
    return blocks


def lint_hcl(text: str, filename: str = "<stdin>") -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for kind, rtype, rname, line, body in _extract_blocks(text):
        ref = f"{kind}.{rtype}.{rname}"
        # 1. IAM policy document & KMS key policy checks (checkov#5305, #8006, trivy#5040)
        if rtype in {"aws_iam_policy_document", "aws_iam_policy", "aws_kms_key_policy", "aws_kms_key"}:
            has_condition = bool(re.search(r'\bcondition\s*\{|"Condition"\s*:', body))
            actions = re.findall(r'"([a-z0-9-]+:[A-Za-z0-9*]+|\*)"', body)
            has_star_res = bool(re.search(r'resources\s*=\s*\[\s*"\*"\s*\]|(?:"Resource"|\bResource\b)\s*[:=]\s*"\*"', body))
            has_star_act = any(a == "*" or a.endswith(":*") for a in actions)
            if has_star_act:
                findings.append({
                    "rule": "TF-IAM-WILDCARD-ACTION",
                    "severity": "high",
                    "file": filename,
                    "line": line,
                    "resource": ref,
                    "message": f"Wildcard IAM action detected in {ref}",
                })
            if has_star_res:
                # Skip if all explicit actions are wildcard-only (trivy#5040)
                explicit = [a for a in actions if ":" in a]
                if explicit and all(a in WILDCARD_ONLY_ACTIONS for a in explicit):
                    pass
                else:
                    sev = "low" if has_condition else "high"
                    msg = (
                        f"Resource='*' constrained by condition block in {ref}"
                        if has_condition
                        else f"Unconstrained Resource='*' in {ref}"
                    )
                    findings.append({
                        "rule": "TF-IAM-WILDCARD-RESOURCE",
                        "severity": sev,
                        "file": filename,
                        "line": line,
                        "resource": ref,
                        "message": msg,
                    })
            if rtype == "aws_kms_key_policy" and re.search(r'(?:"AWS"|\bAWS\b)\s*[:=]\s*"\*"', body):
                findings.append({
                    "rule": "TF-KMS-WILDCARD-PRINCIPAL",
                    "severity": "high",
                    "file": filename,
                    "line": line,
                    "resource": ref,
                    "message": f"Standalone aws_kms_key_policy grants Principal AWS='*' in {ref}",
                })

        # 2. Public ingress 0.0.0.0/0 on sensitive ports
        if rtype in {"aws_security_group", "aws_security_group_rule"}:
            if "0.0.0.0/0" in body or "::/0" in body:
                if re.search(r'from_port\s*=\s*(22|3389|5432|3306|0)\b', body):
                    findings.append({
                        "rule": "TF-SG-PUBLIC-ADMIN-PORT",
                        "severity": "high",
                        "file": filename,
                        "line": line,
                        "resource": ref,
                        "message": f"Security group {ref} exposes admin/DB port to 0.0.0.0/0",
                    })

        # 3. Unencrypted EBS volume
        if rtype == "aws_ebs_volume" and not re.search(r'encrypted\s*=\s*true', body):
            findings.append({
                "rule": "TF-EBS-UNENCRYPTED",
                "severity": "medium",
                "file": filename,
                "line": line,
                "resource": ref,
                "message": f"EBS volume {ref} does not set encrypted = true",
            })
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Terraform HCL IAM & Security Linter")
    parser.add_argument("path", help="Path to .tf file or directory")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    target = pathlib.Path(args.path)
    files = sorted(target.rglob("*.tf")) if target.is_dir() else [target]
    findings = []
    for f in files:
        findings.extend(lint_hcl(f.read_text(encoding="utf-8"), str(f)))
    if args.as_json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity'].upper()}] {f['rule']} {f['file']}:{f['line']} ({f['resource']}): {f['message']}")
    return 1 if any(f["severity"] == "high" for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
