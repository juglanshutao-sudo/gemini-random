#!/usr/bin/env python3
"""Terraform HCL IAM Blast-Radius, Public Ingress & Encryption Linter CLI (V2)."""
from __future__ import annotations
import argparse
import json
import pathlib
import re
from typing import Any

WILDCARD_ONLY_ACTIONS = {
    "logs:ListLogDeliveries", "logs:CreateLogDelivery",
    "ec2:DescribeInstances", "ec2:DescribeRegions", "s3:ListAllMyBuckets",
}


def _strip_hcl_comments(text: str) -> str:
    """Strip #, //, and /* ... */ comments while preserving string literals and newlines."""
    out = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1]); i += 2; continue
            if ch == '"':
                in_str = False
            i += 1
        else:
            if ch == '"':
                in_str = True; out.append(ch); i += 1
            elif ch == "#" or (ch == "/" and i + 1 < n and text[i + 1] == "/"):
                while i < n and text[i] != "\n":
                    i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "*":
                i += 2
                while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                    if text[i] == "\n": out.append("\n")
                    i += 1
                i += 2
            else:
                out.append(ch); i += 1
    return "".join(out)


BLOCK_RE = re.compile(r'^(resource|data)\s+"([^"]+)"\s+"([^"]+)"\s*\{', re.MULTILINE)


def _extract_blocks(clean_text: str) -> list[tuple[str, str, str, int, str]]:
    blocks = []
    for m in BLOCK_RE.finditer(clean_text):
        kind, rtype, rname = m.group(1), m.group(2), m.group(3)
        line = clean_text[:m.start()].count("\n") + 1
        depth = 0
        in_str = False
        end = m.end() - 1
        i = m.end() - 1
        while i < len(clean_text):
            ch = clean_text[i]
            if in_str:
                if ch == "\\" and i + 1 < len(clean_text):
                    i += 2; continue
                if ch == '"': in_str = False
            else:
                if ch == '"': in_str = True
                elif ch == "{": depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        end = i + 1; break
            i += 1
        blocks.append((kind, rtype, rname, line, clean_text[m.start():end]))
    return blocks


def lint_hcl(text: str, filename: str = "<stdin>") -> list[dict[str, Any]]:
    clean = _strip_hcl_comments(text)
    findings: list[dict[str, Any]] = []
    for kind, rtype, rname, line, body in _extract_blocks(clean):
        ref = f"{kind}.{rtype}.{rname}"
        if rtype in {"aws_iam_policy_document", "aws_iam_policy", "aws_kms_key_policy", "aws_kms_key"}:
            # Skip pure Deny statements
            if re.search(r'(?:effect|"Effect"|\bEffect\b)\s*[:=]\s*"Deny"', body) and not re.search(
                r'(?:effect|"Effect"|\bEffect\b)\s*[:=]\s*"Allow"', body
            ):
                continue
            has_condition = bool(re.search(r'\bcondition\s*\{|"Condition"\s*:', body))
            actions = re.findall(r'"([a-z0-9-]+:[A-Za-z0-9*]+|\*)"', body)
            has_star_res = bool(re.search(r'resources\s*=\s*\[\s*"\*"\s*\]|(?:"Resource"|\bResource\b)\s*[:=]\s*"\*"', body))
            has_star_act = any(a == "*" or a.endswith(":*") for a in actions)
            has_not_actions = bool(re.search(r'\bnot_actions\s*=|(?:"NotAction"|\bNotAction\b)\s*[:=]', body))
            if has_not_actions:
                findings.append({"rule": "TF-IAM-NOT-ACTION", "severity": "high", "file": filename, "line": line,
                                 "resource": ref, "message": f"Allow statement uses NotAction/not_actions in {ref}"})
            if has_star_act:
                findings.append({"rule": "TF-IAM-WILDCARD-ACTION", "severity": "high", "file": filename, "line": line,
                                 "resource": ref, "message": f"Wildcard IAM action detected in {ref}"})
            if has_star_res:
                explicit = [a for a in actions if ":" in a]
                if not (explicit and all(a in WILDCARD_ONLY_ACTIONS for a in explicit)):
                    sev = "low" if has_condition else "high"
                    findings.append({"rule": "TF-IAM-WILDCARD-RESOURCE", "severity": sev, "file": filename, "line": line,
                                     "resource": ref, "message": f"Resource='*' in {ref} (condition={has_condition})"})
            if rtype == "aws_kms_key_policy" and re.search(r'(?:"AWS"|\bAWS\b)\s*[:=]\s*"\*"', body):
                findings.append({"rule": "TF-KMS-WILDCARD-PRINCIPAL", "severity": "high", "file": filename, "line": line,
                                 "resource": ref, "message": f"Standalone aws_kms_key_policy grants Principal AWS='*' in {ref}"})
        if rtype in {"aws_security_group", "aws_security_group_rule"}:
            if ("0.0.0.0/0" in body or "::/0" in body) and re.search(r'from_port\s*=\s*(22|3389|5432|3306|0)\b', body):
                findings.append({"rule": "TF-SG-PUBLIC-ADMIN-PORT", "severity": "high", "file": filename, "line": line,
                                 "resource": ref, "message": f"Security group {ref} exposes admin/DB port to 0.0.0.0/0"})
        if rtype == "aws_ebs_volume" and not re.search(r'encrypted\s*=\s*true', body):
            findings.append({"rule": "TF-EBS-UNENCRYPTED", "severity": "medium", "file": filename, "line": line,
                             "resource": ref, "message": f"EBS volume {ref} does not set encrypted = true"})
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Terraform HCL IAM & Security Linter")
    parser.add_argument("path")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    target = pathlib.Path(args.path)
    files = sorted(target.rglob("*.tf")) if target.is_dir() else [target]
    findings = []
    for f in files:
        findings.extend(lint_hcl(f.read_text(encoding="utf-8"), str(f)))
    if args.as_json: print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity'].upper()}] {f['rule']} {f['file']}:{f['line']} ({f['resource']}): {f['message']}")
    return 1 if any(f["severity"] == "high" for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
