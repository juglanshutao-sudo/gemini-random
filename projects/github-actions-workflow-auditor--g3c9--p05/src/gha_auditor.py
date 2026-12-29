#!/usr/bin/env python3
"""Offline GitHub Actions workflow security & reliability auditor."""
from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List

UNTRUSTED_EXPR_RE = re.compile(
    r"\$\{\{\s*github\.event\.(?:issue\.title|issue\.body|pull_request\.title|pull_request\.body|"
    r"pull_request\.head\.ref|comment\.body|review\.body|head_commit\.message|discussion\.title|"
    r"discussion\.body)\s*\}\}"
)
USES_RE = re.compile(r"^\s*-?\s*uses:\s*['\"]?([^'\"\s#]+)['\"]?")
SHA40_RE = re.compile(r"@[0-9a-fA-F]{40}$")
LOCAL_OR_DOCKER_RE = re.compile(r"^(\./|docker://)")


@dataclass
class Finding:
    rule_id: str
    severity: str
    file: str
    line: int
    message: str
    remediation: str


def audit_workflow_text(text: str, filename: str = "workflow.yml") -> List[Finding]:
    findings: List[Finding] = []
    lines = text.splitlines()

    has_top_permissions = False
    has_pr_target = False
    pr_target_line = 0

    in_jobs = False
    current_job = None
    current_job_line = 0
    job_has_timeout = False
    in_run_block = False
    run_indent = 0
    in_checkout_step = False

    def flush_job():
        if current_job and not job_has_timeout:
            findings.append(Finding(
                rule_id="GHA004",
                severity="MEDIUM",
                file=filename,
                line=current_job_line,
                message=f"Job '{current_job}' does not set 'timeout-minutes' (defaults to 360m).",
                remediation="Add 'timeout-minutes: 30' (or appropriate bound) to prevent runaway runner billing.",
            ))

    for idx, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))

        if in_run_block:
            if indent > run_indent:
                if UNTRUSTED_EXPR_RE.search(raw):
                    findings.append(Finding(
                        rule_id="GHA002",
                        severity="CRITICAL",
                        file=filename,
                        line=idx,
                        message="Untrusted github.event.* expression interpolated inside multiline 'run:' shell block.",
                        remediation="Bind the expression to an 'env:' variable and reference \"$VAR\" safely in shell.",
                    ))
                continue
            else:
                in_run_block = False

        if indent == 0 and stripped.startswith("permissions:"):
            has_top_permissions = True
            if "write-all" in stripped:
                findings.append(Finding(
                    rule_id="GHA003",
                    severity="HIGH",
                    file=filename,
                    line=idx,
                    message="Top-level 'permissions: write-all' grants excessive GITHUB_TOKEN privileges.",
                    remediation="Use least-privilege permissions (e.g., 'permissions: { contents: read }').",
                ))

        if re.search(r"\bpull_request_target\b", stripped):
            has_pr_target = True
            pr_target_line = idx

        if indent == 0 and stripped == "jobs:":
            in_jobs = True
            continue
        elif indent == 0 and stripped.endswith(":") and stripped != "jobs:":
            flush_job()
            current_job = None
            in_jobs = False

        if in_jobs and indent == 2 and stripped.endswith(":") and not stripped.startswith("-"):
            flush_job()
            current_job = stripped[:-1].strip()
            current_job_line = idx
            job_has_timeout = False
            in_checkout_step = False
            continue

        if in_jobs and current_job:
            if indent == 4 and stripped.startswith("timeout-minutes:"):
                job_has_timeout = True
            if stripped.startswith("permissions:") and "write-all" in stripped:
                findings.append(Finding(
                    rule_id="GHA003",
                    severity="HIGH",
                    file=filename,
                    line=idx,
                    message=f"Job '{current_job}' sets 'permissions: write-all'.",
                    remediation="Restrict job permissions to the minimal required scopes.",
                ))

            m_uses = USES_RE.match(raw)
            if m_uses:
                ref = m_uses.group(1)
                in_checkout_step = ref.startswith("actions/checkout@")
                if not LOCAL_OR_DOCKER_RE.match(ref) and not SHA40_RE.search(ref):
                    findings.append(Finding(
                        rule_id="GHA001",
                        severity="HIGH",
                        file=filename,
                        line=idx,
                        message=f"Action '{ref}' is not pinned to a full 40-char commit SHA.",
                        remediation="Pin to an immutable commit SHA (e.g., actions/checkout@<40-hex-sha> # v4).",
                    ))

            if in_checkout_step and has_pr_target and re.search(r"ref:\s*.*github\.event\.pull_request\.head\.(sha|ref)", stripped):
                findings.append(Finding(
                    rule_id="GHA005",
                    severity="CRITICAL",
                    file=filename,
                    line=idx,
                    message=f"Dangerous 'pull_request_target' (line {pr_target_line}) checks out untrusted PR head code.",
                    remediation="Avoid checking out PR head in pull_request_target, or switch to 'pull_request' trigger.",
                ))

            m_run = re.match(r"^(\s*)(?:-\s*)?run:\s*(.*)$", raw)
            if m_run:
                val = m_run.group(2).strip()
                if val in ("|", "|-", "|+", ">", ">-", ">+"):
                    in_run_block = True
                    run_indent = indent
                elif UNTRUSTED_EXPR_RE.search(val):
                    findings.append(Finding(
                        rule_id="GHA002",
                        severity="CRITICAL",
                        file=filename,
                        line=idx,
                        message="Untrusted github.event.* expression interpolated inside inline 'run:' command.",
                        remediation="Pass via step 'env:' and quote \"$ENV_VAR\" in shell.",
                    ))

    flush_job()
    if not has_top_permissions and in_jobs is not None:
        findings.append(Finding(
            rule_id="GHA003",
            severity="MEDIUM",
            file=filename,
            line=1,
            message="Missing top-level 'permissions:' block; inherits repository default GITHUB_TOKEN scopes.",
            remediation="Declare explicit top-level 'permissions: { contents: read }'.",
        ))
    return findings


def to_sarif(findings: List[Finding]) -> dict:
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": "github-actions-workflow-auditor", "version": "1.0.0"}},
            "results": [{
                "ruleId": f.rule_id,
                "level": sev_map.get(f.severity, "warning"),
                "message": {"text": f.message},
                "locations": [{"physicalLocation": {
                    "artifactLocation": {"uri": f.file},
                    "region": {"startLine": f.line},
                }}],
            } for f in findings],
        }],
    }


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Offline GitHub Actions workflow security & reliability auditor")
    ap.add_argument("paths", nargs="+", help="Workflow YAML file(s) or directory")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    ap.add_argument("--fail-on", choices=["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default="HIGH")
    args = ap.parse_args(argv)

    files: List[Path] = []
    for p_str in args.paths:
        p = Path(p_str)
        if p.is_dir():
            files.extend(sorted(list(p.glob("*.yml")) + list(p.glob("*.yaml"))))
        elif p.is_file():
            files.append(p)

    all_findings: List[Finding] = []
    for fpath in files:
        all_findings.extend(audit_workflow_text(fpath.read_text(encoding="utf-8"), str(fpath)))

    if args.format == "json":
        print(json.dumps({"findings": [asdict(f) for f in all_findings]}, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(all_findings), indent=2))
    else:
        for f in all_findings:
            print(f"[{f.severity}] {f.rule_id} {f.file}:{f.line} — {f.message}")
        if not all_findings:
            print("No workflow issues found.")

    rank = {"NONE": 99, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
    thresh = rank[args.fail_on]
    return 1 if any(rank.get(f.severity, 0) >= thresh for f in all_findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
