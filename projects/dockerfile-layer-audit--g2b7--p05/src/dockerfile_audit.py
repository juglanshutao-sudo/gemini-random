#!/usr/bin/env python3
"""
P05: dockerfile-layer-audit — Multi-stage Dockerfile linter, cache-busting & security auditor.
Addresses real issues: BuildKit --mount=type=cache & apt-get dist-clean (hadolint#1139, dockle#282),
multi-stage COPY --from trust checks (hadolint#1054), COPY . . before dependency install cache-busting.
Outputs text, JSON, or SARIF 2.1.0.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str  # "error" | "warning" | "info"
    line: int
    stage: str
    message: str
    suggestion: str


def parse_dockerfile_logical_lines(text: str) -> List[Tuple[int, str]]:
    """Join backslash-continued lines while preserving starting 1-based line numbers."""
    raw_lines = text.splitlines()
    logical: List[Tuple[int, str]] = []
    buf = ""
    start_ln = 1
    for idx, line in enumerate(raw_lines, start=1):
        stripped = line.strip()
        if not buf:
            if not stripped or stripped.startswith("#"):
                continue
            start_ln = idx
            if stripped.endswith("\\"):
                buf = stripped[:-1].rstrip() + " "
            else:
                logical.append((start_ln, stripped))
        else:
            if stripped.startswith("#"):
                continue
            if stripped.endswith("\\"):
                buf += stripped[:-1].rstrip() + " "
            else:
                buf += stripped
                logical.append((start_ln, buf.strip()))
                buf = ""
    if buf:
        logical.append((start_ln, buf.strip()))
    return logical


LOCKFILES = (
    "package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "requirements.txt", "pyproject.toml", "poetry.lock", "go.mod", "go.sum",
    "Cargo.toml", "Cargo.lock", "Gemfile", "pom.xml",
)


def audit_dockerfile(text: str, trusted_registries: Optional[List[str]] = None) -> Dict:
    lines = parse_dockerfile_logical_lines(text)
    findings: List[Finding] = []
    stage_aliases: set[str] = set()
    stages: List[Dict] = []
    cur_stage: Optional[Dict] = None

    for ln, stmt in lines:
        m = re.match(r"^([A-Za-z]+)\s+(.*)$", stmt)
        if not m:
            continue
        instr = m.group(1).upper()
        rest = m.group(2).strip()

        if instr == "FROM":
            # Parse optional --platform=... image [AS alias]
            parts = rest.split()
            img = ""
            alias = f"stage_{len(stages)}"
            i = 0
            while i < len(parts):
                if parts[i].startswith("--"):
                    i += 1
                    continue
                if not img:
                    img = parts[i]
                elif parts[i].upper() == "AS" and i + 1 < len(parts):
                    alias = parts[i + 1]
                    stage_aliases.add(alias)
                    i += 1
                i += 1
            cur_stage = {
                "name": alias,
                "image": img,
                "from_line": ln,
                "has_user": False,
                "user_is_root": False,
                "copied_all_line": None,
                "copied_lockfile_line": None,
                "dep_install_line": None,
                "layers": 0,
            }
            stages.append(cur_stage)

            # Check unpinned base image (:latest or missing tag/digest)
            if img.lower() != "scratch" and not img.startswith("$"):
                if "@sha256:" not in img:
                    if ":" not in img.split("/")[-1] or img.endswith(":latest"):
                        findings.append(Finding(
                            "DLA001", "warning", ln, alias,
                            f"Unpinned base image '{img}' breaks reproducible builds.",
                            "Pin an explicit version tag or @sha256 digest."
                        ))
                if trusted_registries:
                    reg = img.split("/")[0] if "/" in img else "docker.io"
                    if reg not in trusted_registries:
                        findings.append(Finding(
                            "DLA008", "error", ln, alias,
                            f"Base image '{img}' is outside trusted registries {trusted_registries}.",
                            "Use an approved registry mirror or digest-pinned base image."
                        ))
            continue

        if cur_stage is None:
            continue
        stage_name = cur_stage["name"]

        if instr in ("RUN", "COPY", "ADD"):
            cur_stage["layers"] += 1

        if instr == "ADD":
            if not re.search(r"\.(tar|tar\.gz|tgz|tar\.xz|tar\.bz2)\b", rest):
                findings.append(Finding(
                    "DLA002", "warning", ln, stage_name,
                    "Use COPY instead of ADD for regular files/URLs to avoid implicit extraction or unverified remote fetches.",
                    "Replace ADD with COPY (or curl/wget with checksum verification in RUN)."
                ))

        elif instr == "COPY":
            # Check COPY --from=<external_image> trust (hadolint#1054)
            m_from = re.search(r"--from=([^\s]+)", rest)
            if m_from:
                src_ref = m_from.group(1)
                if src_ref not in stage_aliases and not src_ref.isdigit():
                    if "@sha256:" not in src_ref and (":" not in src_ref.split("/")[-1] or src_ref.endswith(":latest")):
                        findings.append(Finding(
                            "DLA007", "warning", ln, stage_name,
                            f"Multi-stage COPY --from={src_ref} references an unpinned external image.",
                            "Pin external --from images with an explicit version tag or @sha256 digest."
                        ))
            clean_args = re.sub(r"--[a-z-]+=\S+\s*", "", rest).strip()
            tokens = [Path(tok).name for tok in clean_args.split()]
            if any(tok in LOCKFILES for tok in tokens) and cur_stage["copied_lockfile_line"] is None:
                cur_stage["copied_lockfile_line"] = ln
            if re.match(r"^\.\s+\S+", clean_args) or re.match(r"^\./\s+\S+", clean_args):
                if cur_stage["copied_all_line"] is None:
                    cur_stage["copied_all_line"] = ln

        elif instr == "RUN":
            apt_cache_mount = bool(re.search(r"--mount=[^\s]*type=cache[^\s]*target=/var/(?:cache/apt|lib/apt/lists)", rest))
            apk_cache_mount = bool(re.search(r"--mount=[^\s]*type=cache[^\s]*target=(?:/var/cache/apk|/etc/apk/cache)", rest))
            # apt-get / apt cache bloat check (respecting BuildKit cache mounts & apt-get dist-clean!)
            if re.search(r"\bapt-get\s+install\b", rest):
                has_cleanup = bool(
                    apt_cache_mount
                    or re.search(r"rm\s+-rf\s+/var/lib/apt/lists", rest)
                    or re.search(r"\bapt-get\s+dist-clean\b", rest)
                )
                if not has_cleanup:
                    findings.append(Finding(
                        "DLA003", "warning", ln, stage_name,
                        "apt-get install without cache cleanup or BuildKit cache mount bloats image layers.",
                        "Add '--mount=type=cache,target=/var/cache/apt' or append '&& rm -rf /var/lib/apt/lists/*' (or 'apt-get dist-clean')."
                    ))
                if "--no-install-recommends" not in rest:
                    findings.append(Finding(
                        "DLA004", "info", ln, stage_name,
                        "apt-get install missing --no-install-recommends pulls unnecessary packages.",
                        "Pass '--no-install-recommends' to apt-get install."
                    ))
            if re.search(r"\bapk\s+add\b", rest) and "--no-cache" not in rest and not apk_cache_mount:
                findings.append(Finding(
                    "DLA003", "warning", ln, stage_name,
                    "apk add without --no-cache or BuildKit cache mount retains apk index in layer.",
                    "Use 'apk add --no-cache ...' or '--mount=type=cache'."
                ))
            # Dependency install after COPY . . (cache busting!)
            if re.search(r"\b(pip3?\s+install|npm\s+(ci|install)|yarn\s+install|pnpm\s+install|go\s+mod\s+download|cargo\s+build)\b", rest):
                if cur_stage["copied_all_line"] is not None and (cur_stage["copied_lockfile_line"] is None or cur_stage["copied_all_line"] < cur_stage["copied_lockfile_line"]):
                    findings.append(Finding(
                        "DLA005", "error", ln, stage_name,
                        f"Cache-busting layer order: 'COPY . .' at line {cur_stage['copied_all_line']} runs before dependency install.",
                        "Copy only dependency manifests/lockfiles first, install dependencies, then 'COPY . .'."
                    ))
            # Secret/credential leak pattern in RUN
            if re.search(r"(AWS_SECRET_ACCESS_KEY|GITHUB_TOKEN|NPM_TOKEN|PASSWORD)\s*=", rest):
                findings.append(Finding(
                    "DLA009", "error", ln, stage_name,
                    "Potential secret assigned inline in RUN layer (persists in image history).",
                    "Use BuildKit '--mount=type=secret' instead of inline env/args."
                ))

        elif instr == "USER":
            cur_stage["has_user"] = True
            u = rest.split(":")[0].strip()
            cur_stage["user_is_root"] = u in ("root", "0")

    # Final stage security check: running as root
    if stages:
        final_stage = stages[-1]
        if final_stage["image"].lower() != "scratch" and (not final_stage["has_user"] or final_stage["user_is_root"]):
            findings.append(Finding(
                "DLA006", "warning", final_stage["from_line"], final_stage["name"],
                f"Final stage '{final_stage['name']}' runs as root (no non-root USER instruction).",
                "Create and switch to a non-root USER before ENTRYPOINT/CMD."
            ))

    severity_penalty = {"error": 20, "warning": 8, "info": 2}
    score = max(0, 100 - sum(severity_penalty[f.severity] for f in findings))
    return {
        "score": score,
        "stages": len(stages),
        "finding_count": len(findings),
        "counts": {
            "error": sum(1 for f in findings if f.severity == "error"),
            "warning": sum(1 for f in findings if f.severity == "warning"),
            "info": sum(1 for f in findings if f.severity == "info"),
        },
        "findings": [asdict(f) for f in findings],
    }


def to_sarif(report: Dict, artifact_uri: str) -> Dict:
    sev_map = {"error": "error", "warning": "warning", "info": "note"}
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {
                "driver": {
                    "name": "dockerfile-layer-audit",
                    "version": "1.0.0",
                }
            },
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": sev_map[f["severity"]],
                    "message": {"text": f"{f['message']} Suggestion: {f['suggestion']}"},
                    "locations": [{
                        "physicalLocation": {
                            "artifactLocation": {"uri": artifact_uri},
                            "region": {"startLine": f["line"]},
                        }
                    }],
                }
                for f in report["findings"]
            ],
        }],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Dockerfile cache-busting, layer-bloat & security auditor")
    parser.add_argument("dockerfile", type=Path, help="Path to Dockerfile")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on-error", action="store_true")
    args = parser.parse_args(argv)

    text = args.dockerfile.read_text(encoding="utf-8")
    report = audit_dockerfile(text)

    if args.format == "json":
        print(json.dumps(report, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(report, str(args.dockerfile)), indent=2))
    else:
        print(f"Dockerfile Audit Score: {report['score']}/100 ({report['stages']} stages, {report['finding_count']} findings)")
        for f in report["findings"]:
            print(f"  L{f['line']:>3} [{f['severity'].upper():<7}] {f['rule_id']} ({f['stage']}): {f['message']}")

    return 1 if (args.fail_on_error and report["counts"]["error"] > 0) else 0


if __name__ == "__main__":
    sys.exit(main())
