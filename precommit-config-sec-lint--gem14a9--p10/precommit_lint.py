#!/usr/bin/env python3
"""Zero-dependency .pre-commit-config.yaml Supply-Chain & Pinning Auditor (P10).

Audits pre-commit configurations for supply-chain risks: mutable branch/tag rev values
(recommends full 40-char immutable commit SHA), missing rev on remote repos, insecure
http:// or git:// repo URLs, deprecated/archived hook mirrors, local hooks bypassing
remote pinning, unpinned additional_dependencies, duplicate repos, and missing default_language_version.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

SHA40_RE = re.compile(r"^[0-9a-fA-F]{40}$")
MUTABLE_REVS = {"main", "master", "head", "latest", "develop", "stable"}
DEPRECATED_REPOS = {
    "https://gitlab.com/pycqa/flake8",
    "https://github.com/pre-commit/mirrors-prettier",
    "https://github.com/pre-commit/mirrors-eslint",
}


def _normalize_repo(url: str) -> str:
    u = url.strip().rstrip("/").lower()
    if u.endswith(".git"):
        u = u[:-4]
    return u


def audit_precommit_yaml(text: str) -> list[dict]:
    findings: list[dict] = []

    def add(rule: str, sev: str, line: int, msg: str) -> None:
        findings.append({"rule": rule, "severity": sev, "line": line, "message": msg})

    has_default_lang = False
    current_repo = ""
    current_repo_line = 0
    current_repo_indent = -1
    current_repo_has_rev = False
    in_add_deps = False
    add_deps_indent = -1
    seen_repos: set[str] = set()

    def finalize_repo() -> None:
        if current_repo and current_repo not in ("local", "meta") and not current_repo_has_rev:
            add(
                "PRC-003",
                "HIGH",
                current_repo_line,
                f"Remote repository '{current_repo}' is missing a 'rev:' field.",
            )

    for lineno, raw in enumerate(text.splitlines(), start=1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))

        if indent == 0 and s.startswith("default_language_version:"):
            has_default_lang = True

        # Track additional_dependencies list items (indented deeper than key)
        if in_add_deps and indent <= add_deps_indent:
            in_add_deps = False

        if in_add_deps and s.startswith("- "):
            dep = s[2:].strip().strip("'\"")
            if dep and "==" not in dep and "@" not in dep:
                add(
                    "PRC-007",
                    "MEDIUM",
                    lineno,
                    f"Unpinned additional_dependencies package '{dep}'; pin with exact '==' version.",
                )
            continue

        m_add_inline = re.match(r"^additional_dependencies:\s*\[([^\]]*)\]", s)
        if m_add_inline:
            for item in m_add_inline.group(1).split(","):
                dep = item.strip().strip("'\"")
                if dep and "==" not in dep and "@" not in dep:
                    add(
                        "PRC-007",
                        "MEDIUM",
                        lineno,
                        f"Unpinned additional_dependencies package '{dep}'; pin with exact '==' version.",
                    )
            continue
        if re.match(r"^additional_dependencies:\s*(#.*)?$", s):
            in_add_deps = True
            add_deps_indent = indent
            continue

        # Detect new repo block: '- repo: ...'
        m_repo = re.match(r"^-\s+repo:\s*['\"]?([^'\"#\s]+)['\"]?", s)
        if m_repo:
            finalize_repo()
            current_repo = m_repo.group(1).rstrip("/")
            current_repo_line = lineno
            current_repo_indent = indent
            current_repo_has_rev = False
            norm_repo = _normalize_repo(current_repo)

            if current_repo.lower().startswith(("http://", "git://")):
                add(
                    "PRC-001",
                    "CRITICAL",
                    lineno,
                    f"Insecure repository transport '{current_repo}'; use https://.",
                )
            if norm_repo in DEPRECATED_REPOS:
                add("PRC-002", "MEDIUM", lineno, f"Deprecated or archived pre-commit repository '{current_repo}'.")
            if current_repo == "local":
                add(
                    "PRC-006",
                    "LOW",
                    lineno,
                    "Repository uses 'local' hooks which bypass immutable remote SHA pinning; review local commands carefully.",
                )
            elif current_repo != "meta":
                if norm_repo in seen_repos:
                    add(
                        "PRC-005",
                        "LOW",
                        lineno,
                        f"Duplicate repository block '{current_repo}'; consolidate hooks under one entry.",
                    )
                seen_repos.add(norm_repo)
            continue

        # Only treat rev: at the repo-property indentation level (indent <= current_repo_indent + 2)
        # so nested hook args like '--rev: foo' or deeper keys aren't misparsed.
        m_rev = re.match(r"^rev:\s*['\"]?([^'\"#\s]+)['\"]?", s)
        if m_rev and current_repo and indent <= current_repo_indent + 2:
            current_repo_has_rev = True
            rev = m_rev.group(1)
            if current_repo in ("local", "meta"):
                continue
            if rev.lower() in MUTABLE_REVS:
                add(
                    "PRC-003",
                    "CRITICAL",
                    lineno,
                    f"Mutable branch/ref '{rev}' for {current_repo} (line {current_repo_line}); pin to a 40-char commit SHA.",
                )
            elif not SHA40_RE.match(rev):
                add(
                    "PRC-003",
                    "MEDIUM",
                    lineno,
                    f"Tag/short ref '{rev}' for {current_repo} is mutable; pin to an immutable 40-char commit SHA.",
                )

    finalize_repo()

    if not has_default_lang:
        add("PRC-004", "LOW", 0, "Missing top-level 'default_language_version' for deterministic hook environments.")

    return findings


def self_test() -> int:
    bad = """
repos:
  - repo: git://github.com/example/insecure-hook.git
    rev: main
    hooks:
      - id: lint
        additional_dependencies:
          - types-requests
  - repo: https://gitlab.com/pycqa/flake8.git
    hooks:
      - id: flake8
  - repo: https://GITLAB.COM/pycqa/flake8
    rev: 4.0.1
    hooks:
      - id: flake8-dup
  - repo: local
    hooks:
      - id: custom-sh
        entry: ./run.sh
"""
    f_bad = audit_precommit_yaml(bad)
    rules = {x["rule"] for x in f_bad}
    assert {"PRC-001", "PRC-002", "PRC-003", "PRC-004", "PRC-005", "PRC-006", "PRC-007"}.issubset(
        rules
    ), f"Missing rules: {rules}"
    assert any("missing a 'rev:'" in x["message"] for x in f_bad), "Expected missing rev detection"

    good = """
default_language_version:
  python: python3.12
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: 0123456789abcdef0123456789abcdef01234567
    hooks:
      - id: ruff
        additional_dependencies:
          - ruff==0.8.0
"""
    f_good = audit_precommit_yaml(good)
    assert len(f_good) == 0, f"Expected 0 findings, got {f_good}"
    print(
        "precommit_lint self-test: 2/2 PASS (git://, missing rev, local hook, unpinned additional_dependencies, "
        "case/.git normalized duplicate caught; SHA-pinned config = 0 findings)"
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=".pre-commit-config.yaml Supply-Chain & Pinning Auditor")
    ap.add_argument("file", nargs="?", help="Path to .pre-commit-config.yaml")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.error("Provide a .pre-commit-config.yaml path or --self-test")
    res = audit_precommit_yaml(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    return 1 if any(x["severity"] in ("HIGH", "CRITICAL") for x in res) else 0


if __name__ == "__main__":
    raise SystemExit(main())
