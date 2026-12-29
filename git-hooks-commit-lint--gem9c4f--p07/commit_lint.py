#!/usr/bin/env python3
"""Offline Conventional Commits 1.0.0 & Commit-Message Security Hygiene Linter CLI."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

ALLOWED_TYPES = {"feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore", "revert"}
HEADER_RE = re.compile(r"^([a-z]+)(?:\(([a-z0-9_./-]+)\))?(!)?:\s+(.+)$")
SECRET_PATTERNS = [
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"glpat-[A-Za-z0-9_-]{20,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
]


def lint_commit_message(msg: str) -> List[Dict]:
    findings: List[Dict] = []
    # Preserve original 1-based line numbers while ignoring Git '#' comment lines
    numbered: List[Tuple[int, str]] = [
        (i, l) for i, l in enumerate(msg.splitlines(), 1) if not l.startswith("#")
    ]
    while numbered and not numbered[0][1].strip():
        numbered.pop(0)
    if not numbered:
        return [{"rule": "CMT001", "severity": "HIGH", "line": 1, "message": "Empty commit message."}]

    hdr_lno, hdr_raw = numbered[0]
    header = hdr_raw.strip()

    # Always scan all non-comment lines for leaked secrets, even on Merge/Revert commits!
    for lno, line in numbered:
        for sp in SECRET_PATTERNS:
            if sp.search(line):
                findings.append({"rule": "CMT008", "severity": "CRITICAL", "line": lno, "message": "Possible secret/credential leaked in commit message!"})
                break

    if header.startswith(("Merge ", "Revert \"")):
        return findings

    if header.startswith(("fixup!", "squash!", "WIP")):
        findings.append({"rule": "CMT006", "severity": "HIGH", "line": hdr_lno, "message": f"Temporary/WIP commit prefix detected: '{header[:24]}'."})

    m = HEADER_RE.match(header)
    if not m:
        findings.append({"rule": "CMT002", "severity": "HIGH", "line": hdr_lno, "message": "Header does not follow Conventional Commits format: <type>[optional scope][!]: <description>."})
    else:
        ctype, scope, bang, desc = m.group(1), m.group(2), m.group(3), m.group(4)
        if ctype not in ALLOWED_TYPES:
            findings.append({"rule": "CMT003", "severity": "HIGH", "line": hdr_lno, "message": f"Unknown commit type '{ctype}' (allowed: {', '.join(sorted(ALLOWED_TYPES))})."})
        if len(header) > 72:
            findings.append({"rule": "CMT004", "severity": "MEDIUM", "line": hdr_lno, "message": f"Header length {len(header)} exceeds 72-character limit."})
        if desc.endswith("."):
            findings.append({"rule": "CMT005", "severity": "LOW", "line": hdr_lno, "message": "Commit subject should not end with a trailing period."})

    if len(numbered) > 1 and numbered[1][1].strip() != "":
        findings.append({"rule": "CMT007", "severity": "MEDIUM", "line": numbered[1][0], "message": "Missing blank line separating header from commit body."})

    return findings


def run_self_tests() -> int:
    assert lint_commit_message("feat(auth): add PKCE S256 verifier\n\nSupports RFC 7636.") == []
    assert lint_commit_message("Merge pull request #42 from org/feat") == []

    # V3 critical regression: Merge commit with leaked modern token must STILL trigger CMT008
    merge_leak = "Merge branch 'hotfix'\n\nUsed token sk-proj-abcdefghijklmnop1234567890"
    r_ml = {f["rule"] for f in lint_commit_message(merge_leak)}
    assert "CMT008" in r_ml, f"Merge secret bypass! {r_ml}"

    bad1 = "# comment line\nunknown(api): updated everything with a very long subject line that definitely exceeds seventy-two chars.\nNo blank line body with github_pat_1234567890_abcdefghij1234"
    res1 = lint_commit_message(bad1)
    r1 = {f["rule"] for f in res1}
    assert {"CMT003", "CMT004", "CMT005", "CMT007", "CMT008"}.issubset(r1), f"Missing: {r1}"
    assert any(f["rule"] == "CMT008" and f["line"] == 3 for f in res1), f"Line number shifted: {res1}"

    bad2 = "WIP: quick hack"
    r2 = {f["rule"] for f in lint_commit_message(bad2)}
    assert {"CMT002", "CMT006"}.issubset(r2), f"Missing: {r2}"
    print("commit_lint self-test: 5/5 PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline Conventional Commits & secret-leak linter.")
    ap.add_argument("file", nargs="?", help="Path to commit message file")
    ap.add_argument("--msg", help="Inline commit message string")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    txt = args.msg if args.msg is not None else (Path(args.file).read_text(encoding="utf-8") if args.file else None)
    if txt is None:
        ap.error("Provide a file path, --msg, or --self-test")
    findings = lint_commit_message(txt)
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} L{f['line']}: {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
