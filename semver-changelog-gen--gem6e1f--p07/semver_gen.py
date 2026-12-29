#!/usr/bin/env python3
"""SemVer & Conventional Commits Changelog Generator (Batch 4 P07 - Category C)
Parses Conventional Commits (single-line or multi-line with BREAKING CHANGE / BREAKING-CHANGE footers),
computes next Semantic Version (respecting 0.x pre-1.0 rules and prerelease/build metadata),
and renders Keep-a-Changelog Markdown.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

CC_RE = re.compile(r"^(?P<type>[a-z]+)(?:\((?P<scope>[^)]+)\))?(?P<bang>!)?:\s+(?P<desc>.+)$")
SEMVER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
BREAKING_FOOTER_RE = re.compile(r"(?:^|\n)BREAKING[ -]CHANGE:\s*", re.M)


def split_commit_blocks(text: str) -> List[str]:
    """Split a commits file into individual (potentially multi-line) commit messages.
    Supports explicit '---' separators, blank-line-separated blocks (attaching BREAKING CHANGE
    footers to the preceding commit), and single-line commit lists.
    """
    normalized = text.replace("\r\n", "\n").strip()
    if not normalized:
        return []
    if re.search(r"(?m)^---$", normalized):
        return [blk.strip() for blk in re.split(r"(?m)^---$", normalized) if blk.strip()]

    commits: List[str] = []
    cur: List[str] = []
    for raw in normalized.splitlines():
        line = raw.rstrip()
        if not line.strip():
            # Keep blank line inside current commit only if next non-empty line is a footer/body;
            # we handle this cleanly by recording a separator marker
            if cur:
                cur.append("")
            continue
        is_breaking_footer = bool(re.match(r"^BREAKING[ -]CHANGE:", line))
        if cur and not is_breaking_footer and CC_RE.match(line.strip()):
            commits.append("\n".join(cur).strip())
            cur = [line]
        elif cur and not is_breaking_footer and cur[-1] == "":
            # Previous blank line followed by non-footer non-CC line: start new commit
            commits.append("\n".join(cur).strip())
            cur = [line]
        elif cur and not is_breaking_footer and len(cur) == 1 and not cur[0].startswith("BREAKING"):
            # Consecutive single-line non-CC lines without blank lines -> separate commits
            commits.append("\n".join(cur).strip())
            cur = [line]
        else:
            cur.append(line)
    if cur:
        commits.append("\n".join(cur).strip())
    return [c for c in commits if c]


def parse_commit(msg: str) -> Dict:
    lines = msg.strip().splitlines()
    header = lines[0].strip() if lines else ""
    body = "\n".join(lines[1:])
    has_breaking_footer = bool(BREAKING_FOOTER_RE.search(body))
    m = CC_RE.match(header)
    if not m:
        return {"valid": False, "raw": header, "breaking": has_breaking_footer}
    breaking = bool(m.group("bang")) or has_breaking_footer
    return {
        "valid": True,
        "type": m.group("type"),
        "scope": m.group("scope"),
        "description": m.group("desc").strip(),
        "breaking": breaking,
    }


def compute_next_version(current: str, commits: List[Dict]) -> Tuple[str, str]:
    m = SEMVER_RE.match(current.strip())
    if not m:
        raise ValueError(f"Invalid SemVer: {current}")
    major, minor, patch = map(int, m.groups())
    has_breaking = any(c.get("breaking") for c in commits)
    has_feat = any(c.get("valid") and c.get("type") == "feat" for c in commits)
    has_fix = any(c.get("valid") and c.get("type") in ("fix", "perf") for c in commits)

    if has_breaking:
        if major == 0:
            return f"0.{minor + 1}.0", "MINOR (0.x breaking)"
        return f"{major + 1}.0.0", "MAJOR"
    if has_feat:
        return f"{major}.{minor + 1}.0", "MINOR"
    if has_fix:
        return f"{major}.{minor}.{patch + 1}", "PATCH"
    return f"{major}.{minor}.{patch}", "NONE"


def render_changelog(version: str, commits: List[Dict]) -> str:
    sections: Dict[str, List[str]] = {"Breaking Changes": [], "Features": [], "Bug Fixes": [], "Other": []}
    for c in commits:
        if not c.get("valid"):
            continue
        prefix = f"**{c['scope']}**: " if c.get("scope") else ""
        item = f"- {prefix}{c['description']}"
        if c["breaking"]:
            sections["Breaking Changes"].append(item)
        elif c["type"] == "feat":
            sections["Features"].append(item)
        elif c["type"] in ("fix", "perf"):
            sections["Bug Fixes"].append(item)
        else:
            sections["Other"].append(item)
    out = [f"## [{version}]"]
    for title, items in sections.items():
        if items:
            out.append(f"\n### {title}")
            out.extend(items)
    return "\n".join(out) + "\n"


def release_plan(current: str, raw_commits: List[str]) -> Dict:
    parsed = [parse_commit(c) for c in raw_commits if c.strip()]
    nxt, bump = compute_next_version(current, parsed)
    return {"current": current, "next": nxt, "bump": bump, "changelog": render_changelog(nxt, parsed)}


def main(argv: List[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="SemVer & Conventional Commits Changelog Generator")
    p.add_argument("--current", required=True, help="Current semver (e.g. 1.2.3 or 1.2.3-rc.1)")
    p.add_argument("commits_file", help="Commit messages file (single-line or multi-line blocks)")
    args = p.parse_args(argv)
    raw_text = Path(args.commits_file).read_text(encoding="utf-8")
    rep = release_plan(args.current, split_commit_blocks(raw_text))
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
