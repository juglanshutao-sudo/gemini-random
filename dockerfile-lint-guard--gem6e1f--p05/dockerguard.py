#!/usr/bin/env python3
"""Dockerfile Lint Guard — Zero-Dependency Container Security & Best-Practice Linter (Batch 4 P05 - Category C)
Detects unpinned :latest images, root execution (including later USER root resets),
curl/wget piped to shell (including /bin/sh or /usr/bin/env bash), uncleaned apt caches,
remote ADD URLs, and hardcoded ENV secrets (both KEY=VAL and legacy KEY VAL syntax)
across single-stage and multi-stage Dockerfiles.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Dict, List


def _logical_lines(text: str) -> List[tuple[int, str]]:
    out: List[tuple[int, str]] = []
    buf = ""
    start_ln = 1
    for idx, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            # Skip blank lines and comments even inside line continuations
            continue
        if not buf:
            start_ln = idx
        if stripped.endswith("\\"):
            buf += stripped[:-1] + " "
        else:
            buf += stripped
            out.append((start_ln, re.sub(r"\s+", " ", buf).strip()))
            buf = ""
    if buf.strip():
        out.append((start_ln, re.sub(r"\s+", " ", buf).strip()))
    return out


def _extract_from_image(rest: str) -> str:
    """Extract the base image reference from a FROM instruction, skipping --flags."""
    for tok in rest.split():
        if tok.startswith("--"):
            continue
        return tok
    return ""


def _is_root_user(user_spec: str) -> bool:
    primary = user_spec.strip().lower().split(":", 1)[0]
    return primary in ("root", "0", "")


def lint_dockerfile(text: str) -> Dict:
    lines = _logical_lines(text)
    findings: List[Dict] = []
    stages: List[Dict] = []
    cur_stage: Dict | None = None

    for ln, line in lines:
        parts = line.split(None, 1)
        instr = parts[0].upper()
        rest = parts[1] if len(parts) > 1 else ""

        if instr == "FROM":
            img = _extract_from_image(rest)
            cur_stage = {"line": ln, "image": img, "has_non_root_user": False}
            stages.append(cur_stage)
            if img and img.lower() != "scratch" and ("@sha256:" not in img) and (":" not in img or img.endswith(":latest")):
                findings.append({"line": ln, "rule_id": "DL3007_UNPINNED_IMAGE", "severity": "HIGH",
                                 "message": f"Base image '{img}' is unpinned or uses :latest."})
        elif instr == "USER":
            if cur_stage is not None:
                cur_stage["has_non_root_user"] = not _is_root_user(rest)
        elif instr == "RUN":
            if re.search(
                r"\b(?:curl|wget)\b.*\|\s*(?:/[^\s]*/)?(?:env\s+)?(?:ba|da|a|z)?sh\b",
                rest,
                re.I,
            ):
                findings.append({"line": ln, "rule_id": "SEC001_PIPE_TO_SHELL", "severity": "CRITICAL",
                                 "message": "Piping remote curl/wget output directly into a shell is unsafe."})
            if re.search(r"\bapt-get\s+install\b", rest, re.I) and "rm -rf /var/lib/apt/lists" not in rest:
                findings.append({"line": ln, "rule_id": "DL3009_UNCLEANED_APT", "severity": "MEDIUM",
                                 "message": "apt-get install without removing /var/lib/apt/lists/* bloats image layers."})
        elif instr == "ADD":
            if re.search(r"https?://", rest, re.I):
                findings.append({"line": ln, "rule_id": "DL3020_ADD_REMOTE_URL", "severity": "HIGH",
                                 "message": "Use COPY or curl with checksum verification instead of ADD with remote URLs."})
        elif instr == "ENV":
            if re.search(
                r"\b(?:PASSWORD|SECRET|API_KEY|TOKEN|PRIVATE_KEY)[A-Z0-9_]*(?:\s*=\s*\S+|\s+\S+)",
                rest,
                re.I,
            ):
                findings.append({"line": ln, "rule_id": "SEC002_HARDCODED_SECRET", "severity": "CRITICAL",
                                 "message": "Hardcoded secret/credential detected in ENV instruction."})

    if stages and not stages[-1]["has_non_root_user"]:
        findings.append({"line": stages[-1]["line"], "rule_id": "SEC003_ROOT_USER", "severity": "HIGH",
                         "message": "Final build stage does not switch to a non-root USER."})

    has_blocking = any(f["severity"] in ("CRITICAL", "HIGH") for f in findings)
    return {
        "stages": len(stages),
        "finding_count": len(findings),
        "status": "FAIL" if has_blocking else "PASS",
        "findings": findings,
    }


def main(argv: List[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Dockerfile Lint Guard")
    p.add_argument("dockerfile", help="Path to Dockerfile")
    args = p.parse_args(argv)
    rep = lint_dockerfile(Path(args.dockerfile).read_text(encoding="utf-8"))
    print(json.dumps(rep, indent=2))
    return 2 if rep["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
