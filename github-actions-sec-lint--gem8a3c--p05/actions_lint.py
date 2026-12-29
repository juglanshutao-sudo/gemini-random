#!/usr/bin/env python3
"""GitHub Actions Workflow Security Linter CLI (Batch 5 P05 - Category C)
Zero-dependency static analyzer for GitHub Actions YAML workflows detecting:
- GHA001: Unpinned third-party actions (tag/branch instead of 40-char commit SHA)
- GHA002: pull_request_target combined with untrusted PR head checkout (comment-stripped, quoted/head_ref aware)
- GHA003: Untrusted expression injection (${{ github.event.* }}) inside inline or multiline run: blocks
- GHA004: Overly broad permissions: write-all (top-level or job-level) or missing top-level permissions
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Dict, List

SHA40_RE = re.compile(r"^[0-9a-f]{40}$", re.I)
UNTRUSTED_EXPR_RE = re.compile(
    r"\$\{\{[^}]*\bgithub\.event\.(?:issue\.(?:title|body)|pull_request\.(?:title|body|head\.ref|head\.label)|comment\.body|review\.body|head_commit\.message|commits\[[^\]]+\]\.message)\b[^}]*\}\}",
    re.I,
)
BLOCK_SCALAR_RE = re.compile(r"^[|>][+-]?\d*(?:\s+#.*)?$")


def _strip_comments(yaml_text: str) -> str:
    out = []
    for raw in yaml_text.splitlines():
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        out.append(raw)
    return "\n".join(out)


def lint_workflow(yaml_text: str) -> Dict:
    lines = yaml_text.splitlines()
    uncommented = _strip_comments(yaml_text)
    findings: List[Dict] = []

    has_pr_target = bool(re.search(r"\bpull_request_target\b", uncommented))
    has_untrusted_checkout = bool(
        re.search(
            r"ref:\s*['\"]?\$\{\{\s*(?:github\.event\.pull_request\.head\.(?:sha|ref)|github\.head_ref)\s*\}\}['\"]?",
            uncommented,
            re.I,
        )
    )
    if has_pr_target and has_untrusted_checkout:
        findings.append({
            "line": 1,
            "rule_id": "GHA002_PWN_REQUEST",
            "severity": "CRITICAL",
            "message": "Workflow triggers on pull_request_target and checks out untrusted PR head code.",
        })

    has_top_permissions = False
    in_run_block = False
    run_indent = 0

    for idx, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))

        if stripped.startswith("permissions:"):
            if indent == 0:
                has_top_permissions = True
            if "write-all" in stripped:
                findings.append({
                    "line": idx,
                    "rule_id": "GHA004_WRITE_ALL_PERMS",
                    "severity": "HIGH",
                    "message": "permissions: write-all violates least privilege.",
                })

        if in_run_block and indent <= run_indent:
            in_run_block = False

        # Detect uses: owner/repo@ref
        m_uses = re.match(r"^(?:-\s*)?uses:\s*['\"]?([^'\"\s#]+)['\"]?", stripped)
        if m_uses:
            action = m_uses.group(1)
            if not action.startswith("./") and not action.startswith("docker://") and "@" in action:
                _, ref = action.rsplit("@", 1)
                if not SHA40_RE.match(ref):
                    findings.append({
                        "line": idx,
                        "rule_id": "GHA001_UNPINNED_ACTION",
                        "severity": "HIGH",
                        "message": f"Action '{action}' is pinned to mutable ref '{ref}' instead of a 40-char commit SHA.",
                    })

        # Detect run: inline or multiline block (supporting |-, >-, |2, and trailing comments)
        m_run = re.match(r"^(?:-\s*)?run:\s*(.*)$", stripped)
        if m_run:
            rest = m_run.group(1).strip()
            if BLOCK_SCALAR_RE.match(rest):
                in_run_block = True
                run_indent = indent
            elif UNTRUSTED_EXPR_RE.search(rest):
                findings.append({
                    "line": idx,
                    "rule_id": "GHA003_SCRIPT_INJECTION",
                    "severity": "CRITICAL",
                    "message": "Untrusted github.event expression interpolated directly inside run: command.",
                })
        elif in_run_block:
            if UNTRUSTED_EXPR_RE.search(stripped):
                findings.append({
                    "line": idx,
                    "rule_id": "GHA003_SCRIPT_INJECTION",
                    "severity": "CRITICAL",
                    "message": "Untrusted github.event expression interpolated directly inside multiline run: block.",
                })

    if not has_top_permissions:
        findings.append({
            "line": 1,
            "rule_id": "GHA004_MISSING_PERMISSIONS",
            "severity": "MEDIUM",
            "message": "Workflow does not declare explicit top-level GITHUB_TOKEN permissions (recommend permissions: read-all or contents: read).",
        })

    blocking = any(f["severity"] in ("CRITICAL", "HIGH") for f in findings)
    return {
        "status": "FAIL" if blocking else "PASS",
        "finding_count": len(findings),
        "findings": findings,
    }


def main(argv: List[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="GitHub Actions Security Linter")
    p.add_argument("workflow_file", help="Path to workflow YAML file")
    args = p.parse_args(argv)
    rep = lint_workflow(Path(args.workflow_file).read_text(encoding="utf-8"))
    print(json.dumps(rep, indent=2))
    return 2 if rep["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
