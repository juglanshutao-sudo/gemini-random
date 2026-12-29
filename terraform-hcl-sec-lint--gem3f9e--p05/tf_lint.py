#!/usr/bin/env python3
"""Offline Terraform HCL Security & Cloud Hygiene Linter CLI."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple


def strip_hcl_comments(text: str) -> str:
    """Remove #, //, and /* ... */ comments while preserving string literals and line numbers."""
    out = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
        elif ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif ch == "#" or (ch == "/" and i + 1 < n and text[i + 1] == "/"):
            while i < n and text[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                if text[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def extract_named_subblocks(text: str, keyword: str) -> List[str]:
    """Extract balanced `{ ... }` bodies for a nested block keyword (string-aware)."""
    blocks: List[str] = []
    pat = re.compile(rf"\b{re.escape(keyword)}\s*\{{")
    pos = 0
    while True:
        m = pat.search(text, pos)
        if not m:
            break
        idx = m.end()
        depth = 1
        in_str = False
        while idx < len(text) and depth > 0:
            ch = text[idx]
            if in_str:
                if ch == "\\" and idx + 1 < len(text):
                    idx += 2
                    continue
                if ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
            idx += 1
        blocks.append(text[m.end() : idx - 1])
        pos = idx
    return blocks


def extract_resource_blocks(clean: str) -> List[Tuple[str, str, int, str]]:
    """Extract top-level resource \"type\" \"name\" { ... } blocks with balanced braces."""
    blocks = []
    pat = re.compile(r'\bresource\s+"([^"]+)"\s+"([^"]+)"\s*\{')
    pos = 0
    while True:
        m = pat.search(clean, pos)
        if not m:
            break
        rtype, rname = m.group(1), m.group(2)
        start_line = clean[: m.start()].count("\n") + 1
        idx = m.end()
        depth = 1
        in_str = False
        while idx < len(clean) and depth > 0:
            ch = clean[idx]
            if in_str:
                if ch == "\\" and idx + 1 < len(clean):
                    idx += 2
                    continue
                if ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
            idx += 1
        body = clean[m.end() : idx - 1]
        blocks.append((rtype, rname, start_line, body))
        pos = idx
    return blocks


def audit_hcl(text: str) -> List[Dict]:
    clean = strip_hcl_comments(text)
    findings: List[Dict] = []

    # Global secret pattern checks (ignoring comments & ${...} interpolations)
    for lno, line in enumerate(clean.splitlines(), 1):
        if re.search(r'\bAKIA[0-9A-Z]{16}\b', line):
            findings.append({"rule": "TF001", "severity": "CRITICAL", "line": lno, "resource": "global", "message": "Hardcoded AWS Access Key ID (AKIA...) detected."})
        if re.search(r'\b(password|secret_key|master_password)\s*=\s*"(?!\$\{)[^"]{4,}"', line, re.I):
            findings.append({"rule": "TF002", "severity": "CRITICAL", "line": lno, "resource": "global", "message": "Hardcoded literal secret/password string (use variable or secrets manager)."})

    for rtype, rname, lno, body in extract_resource_blocks(clean):
        res_id = f"{rtype}.{rname}"
        if rtype in {"aws_s3_bucket", "aws_s3_bucket_acl"}:
            if re.search(r'\bacl\s*=\s*"(public-read|public-read-write|authenticated-read)"', body):
                findings.append({"rule": "TF003", "severity": "CRITICAL", "line": lno, "resource": res_id, "message": "S3 bucket exposes public ACL."})

        if rtype in {"aws_security_group", "aws_security_group_rule"}:
            # Brace- and string-aware extraction of nested ingress blocks
            ingresses = extract_named_subblocks(body, "ingress")
            targets = ingresses if ingresses else ([body] if re.search(r'\btype\s*=\s*"ingress"', body) else [])
            for blk in targets:
                if re.search(r'"(0\.0\.0\.0/0|::/0)"', blk):
                    m_from = re.search(r'\bfrom_port\s*=\s*(\d+)', blk)
                    m_to = re.search(r'\bto_port\s*=\s*(\d+)', blk)
                    p_from = int(m_from.group(1)) if m_from else 0
                    p_to = int(m_to.group(1)) if m_to else 65535
                    if (p_from <= 22 <= p_to) or (p_from <= 3389 <= p_to) or (p_from == 0 and p_to == 0):
                        findings.append({"rule": "TF004", "severity": "HIGH", "line": lno, "resource": res_id, "message": f"Security group ingress opens sensitive port range ({p_from}-{p_to}) to 0.0.0.0/0 or ::/0."})

        if rtype == "aws_ebs_volume":
            if not re.search(r'\bencrypted\s*=\s*true\b', body):
                findings.append({"rule": "TF005", "severity": "HIGH", "line": lno, "resource": res_id, "message": "EBS volume does not explicitly set encrypted = true."})

        if rtype == "aws_db_instance":
            if not re.search(r'\bstorage_encrypted\s*=\s*true\b', body):
                findings.append({"rule": "TF006", "severity": "HIGH", "line": lno, "resource": res_id, "message": "RDS instance does not set storage_encrypted = true."})
            if re.search(r'\bpublicly_accessible\s*=\s*true\b', body):
                findings.append({"rule": "TF007", "severity": "CRITICAL", "line": lno, "resource": res_id, "message": "RDS instance is publicly_accessible = true."})

        if rtype in {"aws_iam_policy", "aws_iam_role_policy"}:
            # Support both JSON ("Action": "*" / ["*"]) and HCL jsonencode (Action = "*" / ["*"])
            has_wild_act = bool(re.search(r'(?:"Action"|\bAction)\s*[:=]\s*(?:"\*"|\[[^\]]*"\*"[^\]]*\])', body, re.S))
            has_wild_res = bool(re.search(r'(?:"Resource"|\bResource)\s*[:=]\s*(?:"\*"|\[[^\]]*"\*"[^\]]*\])', body, re.S))
            if has_wild_act and has_wild_res:
                findings.append({"rule": "TF008", "severity": "HIGH", "line": lno, "resource": res_id, "message": "IAM policy grants wildcard Action '*' on Resource '*'."})

    return findings


def run_self_tests() -> int:
    bad_tf = """
# Commented secret password = "ignored"
resource "aws_s3_bucket" "logs" {
  bucket = "demo-logs"
  acl    = "public-read"
}
resource "aws_security_group" "ssh_open" {
  ingress {
    description = "SSH {braces inside string}"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
resource "aws_ebs_volume" "vol" {
  availability_zone = "us-east-1a"
  size              = 40
}
resource "aws_db_instance" "db" {
  engine              = "postgres"
  password            = "super$ecret123"
  publicly_accessible = true
}
resource "aws_iam_policy" "admin" {
  policy = jsonencode({
    Statement = [{
      Effect   = "Allow"
      Action   = ["*"]
      Resource = ["*"]
    }]
  })
}
"""
    f1 = audit_hcl(bad_tf)
    rules = {x["rule"] for x in f1}
    assert {"TF002", "TF003", "TF004", "TF005", "TF006", "TF007", "TF008"}.issubset(rules), f"Missing: {rules}"

    good_tf = """
resource "aws_ebs_volume" "vol" {
  availability_zone = "us-east-1a"
  size              = 40
  encrypted         = true
}
resource "aws_db_instance" "db" {
  engine              = "postgres"
  password            = "${var.db_password}"
  storage_encrypted   = true
  publicly_accessible = false
}
resource "aws_security_group" "web" {
  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
"""
    f2 = audit_hcl(good_tf)
    assert f2 == [], f"Expected 0 findings, got {f2}"
    print("tf_lint self-test: 3/3 PASS (incl. V3 nested-brace & jsonencode regression)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline Terraform HCL security linter.")
    ap.add_argument("files", nargs="*")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    if not args.files:
        ap.print_usage(sys.stderr)
        return 2
    out = []
    for f in args.files:
        try:
            content = Path(f).read_text(encoding="utf-8")
        except OSError as exc:
            print(f"Error reading {f}: {exc}", file=sys.stderr)
            return 2
        for item in audit_hcl(content):
            item["file"] = f
            out.append(item)
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        for x in out:
            print(f"[{x['severity']}] {x['rule']} {x['resource']} L{x['line']}: {x['message']}")
    return 1 if any(x["severity"] in {"CRITICAL", "HIGH"} for x in out) else 0


if __name__ == "__main__":
    sys.exit(main())
