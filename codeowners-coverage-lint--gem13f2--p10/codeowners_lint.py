#!/usr/bin/env python3
"""Zero-dependency GitHub/GitLab CODEOWNERS Syntax, Shadowing & Coverage Linter (P10).

Parses CODEOWNERS files, validates owner syntax (@user, @org/team, email), detects
shadowed/unreachable rules (last-match-wins), and optionally audits repo file coverage.
V3: Compiles gitignore-style regexes so single '*' never crosses '/' while '**' crosses
directories, detects structural directory subsumption shadowing in OWN-004 (e.g. /src/api/v1/
shadowed by later /src/api/), and excludes invalid OWN-001 rules from active matching.
"""
from __future__ import annotations

import argparse
import json
import re
from functools import lru_cache
from pathlib import Path

OWNER_RE = re.compile(
    r"^(?:@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:/[A-Za-z0-9_.-]+)?|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})$"
)


@lru_cache(maxsize=512)
def _compile_glob(pattern: str) -> re.Pattern[str]:
    """Compile a gitignore/CODEOWNERS glob where '*' matches [^/]* and '**' matches .*."""
    p = pattern.strip()
    if p == "*":
        return re.compile(r"^.*$")
    anchored = p.startswith("/")
    dir_only = p.endswith("/")
    body = p.strip("/")
    # If pattern contains a slash inside (before stripping trailing '/'), it is anchored per gitignore spec
    if "/" in body:
        anchored = True

    out: list[str] = []
    i = 0
    n = len(body)
    while i < n:
        if body[i:i + 2] == "**":
            if i + 2 < n and body[i + 2] == "/":
                out.append("(?:.*/)?")
                i += 3
            else:
                out.append(".*")
                i += 2
        elif body[i] == "*":
            out.append("[^/]*")
            i += 1
        elif body[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(body[i]))
            i += 1
    core = "".join(out)
    prefix = "^" if anchored else "(?:^|.*/)"
    suffix = "/.*$" if dir_only else "(?:/.*)?$"
    return re.compile(prefix + core + suffix)


def pattern_matches(pattern: str, rel_path: str) -> bool:
    path = rel_path.lstrip("/")
    return bool(_compile_glob(pattern).match(path))


def _pattern_subsumes(later: str, earlier: str) -> bool:
    """Return True if a later CODEOWNERS rule completely shadows an earlier rule."""
    if later == "*" or later == earlier:
        return True
    # Directory prefix subsumption: e.g., later='/src/api/' shadows earlier='/src/api/v1/' or '/src/api/app.py'
    if later.endswith("/") and "*" not in later and "?" not in later:
        l_norm = later.lstrip("/")
        e_norm = earlier.lstrip("/")
        if later.startswith("/"):
            if earlier.startswith("/") and e_norm.startswith(l_norm):
                return True
        else:
            if e_norm.startswith(l_norm) or f"/{l_norm}" in f"/{e_norm}":
                return True
    # Universal extension/glob subsumption: e.g., later='*.py' shadows earlier='/src/app.py'
    if "*" not in earlier and "?" not in earlier and not earlier.endswith("/"):
        if pattern_matches(later, earlier.lstrip("/")):
            return True
    return False


def audit_codeowners(text: str, repo_files: list[str] | None = None) -> list[dict]:
    findings: list[dict] = []
    rules: list[tuple[int, str, list[str]]] = []

    def add(rule: str, sev: str, line: int, msg: str) -> None:
        findings.append({"rule": rule, "severity": sev, "line": line, "message": msg})

    for lineno, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if " #" in stripped:
            stripped = stripped.split(" #", 1)[0].strip()
        tokens = stripped.split()
        pat, owners = tokens[0], tokens[1:]

        # OWN-001: Negation or brace expansion unsupported in GitHub CODEOWNERS
        if pat.startswith("!") or "{" in pat or "}" in pat:
            add("OWN-001", "HIGH", lineno, f"Unsupported CODEOWNERS pattern syntax '{pat}' (negation/braces not supported).")
            continue  # Do not add invalid pattern to active rules

        # OWN-002: Rule with no owners (intentional unown or bug)
        if not owners:
            add("OWN-002", "MEDIUM", lineno, f"Pattern '{pat}' specifies no owners (clears ownership for matched paths).")

        # OWN-003: Invalid owner handle/email
        for ow in owners:
            if not OWNER_RE.match(ow):
                add("OWN-003", "HIGH", lineno, f"Invalid owner syntax '{ow}' (expected @user, @org/team, or email).")

        rules.append((lineno, pat, owners))

    # OWN-004: Last-match-wins shadowing & structural subsumption check
    for i, (ln_i, pat_i, _) in enumerate(rules):
        for ln_j, pat_j, _ in rules[i + 1:]:
            if _pattern_subsumes(pat_j, pat_i):
                add("OWN-004", "HIGH", ln_i, f"Rule '{pat_i}' (line {ln_i}) is completely shadowed by later rule '{pat_j}' (line {ln_j}).")
                break

    # OWN-005: Unowned files when repo_files provided
    if repo_files is not None:
        for rf in repo_files:
            matched_owners: list[str] = []
            for _, pat, owners in rules:
                if pattern_matches(pat, rf):
                    matched_owners = owners
            if not matched_owners:
                add("OWN-005", "MEDIUM", 0, f"Repository file '{rf}' has no effective CODEOWNERS coverage.")

    return findings


def self_test() -> int:
    # Verify single '*' does NOT cross '/' while '**' does
    assert pattern_matches("/docs/*.md", "docs/guide.md") is True
    assert pattern_matches("/docs/*.md", "docs/sub/guide.md") is False
    assert pattern_matches("/docs/**/*.md", "docs/sub/guide.md") is True

    bad = """
# Team ownership
/src/api/v1/ @api-v1-team
/src/api/ @backend-team
!excluded.txt @ops
/docs/ bad_owner_handle
* @fallback-org/core
"""
    f_bad = audit_codeowners(bad, repo_files=["src/api/main.py", "README.md"])
    rules = {x["rule"] for x in f_bad}
    assert {"OWN-001", "OWN-003", "OWN-004"}.issubset(rules), f"Missing rules: {rules}"
    assert any("/src/api/v1/" in x["message"] and "/src/api/" in x["message"] for x in f_bad), "Missed directory subsumption shadowing"
    assert not any("!excluded.txt" in x["message"] and x["rule"] == "OWN-004" for x in f_bad), "Invalid OWN-001 rule leaked into active rules"

    f_cov = audit_codeowners("/src/*.py @org/devs\n", repo_files=["src/app.py", "src/nested/deep.py"])
    assert any(x["rule"] == "OWN-005" and "src/nested/deep.py" in x["message"] for x in f_cov)

    good = """
* @org/platform
/src/api/ @org/backend alice@example.com
*.md @org/docs
"""
    assert len(audit_codeowners(good, repo_files=["src/api/v1.py", "README.md"])) == 0
    print("codeowners_lint self-test: 4/4 PASS (gitignore * vs ** glob, directory subsumption shadowing, OWN-001 exclusion & coverage verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="CODEOWNERS Syntax, Shadowing & Coverage Linter")
    ap.add_argument("file", nargs="?", help="Path to CODEOWNERS file")
    ap.add_argument("--repo", help="Optional repository root to check file coverage")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.error("Provide a CODEOWNERS path or --self-test")
    repo_files = None
    if args.repo:
        root = Path(args.repo)
        repo_files = [str(p.relative_to(root)) for p in root.rglob("*") if p.is_file() and ".git" not in p.parts]
    res = audit_codeowners(Path(args.file).read_text(encoding="utf-8"), repo_files=repo_files)
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    return 1 if any(x["severity"] == "HIGH" for x in res) else 0


if __name__ == "__main__":
    raise SystemExit(main())
