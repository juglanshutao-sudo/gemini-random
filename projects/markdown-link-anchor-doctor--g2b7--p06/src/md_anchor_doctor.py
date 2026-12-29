#!/usr/bin/env python3
"""
P06: markdown-link-anchor-doctor — Offline Markdown broken link & GitHub-slug anchor auditor.
Handles CJK/Unicode GitHub heading slugs, duplicate-heading collision counters (-1, -2),
explicit <a id>/<a name> anchors, fenced-code/inline-code exclusion, GitHub #L10 line-range fragments,
and Levenshtein closest-anchor suggestions.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import unquote


@dataclass
class LinkIssue:
    file: str
    line: int
    kind: str  # "broken_file" | "broken_anchor" | "binary_fragment"
    target: str
    message: str
    suggestion: Optional[str] = None


def github_slugify(heading: str) -> str:
    """GitHub-compatible heading slugifier preserving CJK/Unicode letters and digits."""
    # Strip inline markdown formatting
    s = re.sub(r"`([^`]*)`", r"\1", heading)
    s = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.strip().lower()
    out_chars: List[str] = []
    for ch in s:
        cat = unicodedata.category(ch)
        if ch in (" ", "-"):
            out_chars.append("-")
        elif ch == "_":
            out_chars.append("_")
        elif cat[0] in ("L", "N"):
            out_chars.append(ch)
        # Punctuation and symbols are stripped per github-slugger
    return "".join(out_chars)


def levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def closest_anchor(target: str, valid_anchors: Set[str]) -> Optional[str]:
    if not valid_anchors:
        return None
    best = min(valid_anchors, key=lambda a: levenshtein(target, a))
    dist = levenshtein(target, best)
    return best if dist <= max(3, len(target) // 2) else None


def strip_fenced_and_inline_code(lines: List[str]) -> List[Tuple[int, str]]:
    """Return (line_no, cleaned_line) skipping fenced code blocks (``` or ~~~) and HTML comments."""
    out: List[Tuple[int, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    in_comment = False

    for idx, line in enumerate(lines, start=1):
        stripped = line.lstrip()
        m_fence = re.match(r"^(`{3,}|~{3,})", stripped)
        if not in_comment and m_fence:
            marker = m_fence.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                continue
            elif marker[0] == fence_char and len(marker) >= fence_len and stripped[len(marker):].strip() == "":
                in_fence = False
                continue
        if in_fence:
            continue

        # Strip multi-backtick inline code spans before scanning HTML comments or anchors
        cur = re.sub(r'(`+)(?:(?!\1).)+?\1', '', line)
        if in_comment:
            if "-->" in cur:
                cur = cur.split("-->", 1)[1]
                in_comment = False
            else:
                continue
        while "<!--" in cur:
            before, after = cur.split("<!--", 1)
            if "-->" in after:
                cur = before + after.split("-->", 1)[1]
            else:
                cur = before
                in_comment = True
                break
        out.append((idx, cur))
    return out


def extract_anchors(text: str) -> Set[str]:
    anchors: Set[str] = set()
    slug_counts: Counter[str] = Counter()
    for _, line in strip_fenced_and_inline_code(text.splitlines()):
        # ATX headings (# Heading)
        m_h = re.match(r"^\s{0,3}#{1,6}\s+(.+?)(?:\s+#+\s*)?$", line)
        if m_h:
            base = github_slugify(m_h.group(1))
            if base:
                cnt = slug_counts[base]
                slug_counts[base] += 1
                anchors.add(base if cnt == 0 else f"{base}-{cnt}")
        # Explicit HTML <a id="..."> or <a name="..."> or any id="..."
        for m_id in re.finditer(r'<(?:a|h[1-6]|div|span)\b[^>]*\b(?:id|name)=["\']([^"\']+)["\']', line, re.IGNORECASE):
            anchors.add(m_id.group(1).strip().lower())
    return anchors


LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\((?:<([^>]+)>|((?:[^()\s]|\([^()\s]*\))+))(?:\s+\"[^\"]*\")?\)")
GITHUB_LINE_FRAG_RE = re.compile(r"^L\d+(?:-L\d+)?$", re.IGNORECASE)
TEXT_EXTS = {".md", ".markdown", ".mdx", ".html", ".htm", ".txt"}


def audit_directory(root: Path) -> Dict:
    md_files = sorted(root.rglob("*.md"))
    anchor_cache: Dict[Path, Set[str]] = {}
    for mf in md_files:
        anchor_cache[mf.resolve()] = extract_anchors(mf.read_text(encoding="utf-8", errors="replace"))

    issues: List[LinkIssue] = []
    links_checked = 0

    for mf in md_files:
        text = mf.read_text(encoding="utf-8", errors="replace")
        rel_file = str(mf.relative_to(root))
        for ln, line in strip_fenced_and_inline_code(text.splitlines()):
            # Remove inline code spans before scanning links
            no_code = re.sub(r"`[^`]+`", "", line)
            for m in LINK_RE.finditer(no_code):
                raw_target = (m.group(1) or m.group(2) or '').strip()
                if raw_target.startswith(("http://", "https://", "mailto:", "tel:", "data:")):
                    continue
                links_checked += 1
                if "#" in raw_target:
                    path_part, frag = raw_target.split("#", 1)
                else:
                    path_part, frag = raw_target, ""
                path_part = unquote(path_part)
                frag_decoded = unquote(frag).strip().lower()

                target_path = (mf.parent / path_part).resolve() if path_part else mf.resolve()
                if not target_path.exists():
                    issues.append(LinkIssue(
                        rel_file, ln, "broken_file", raw_target,
                        f"Target file does not exist: '{path_part}'"
                    ))
                    continue

                if frag:
                    if GITHUB_LINE_FRAG_RE.match(frag):
                        continue  # Whitelist GitHub line-range fragments (#L10, #L10-L20)
                    if target_path.is_dir():
                        continue
                    if target_path.suffix.lower() not in TEXT_EXTS:
                        issues.append(LinkIssue(
                            rel_file, ln, "binary_fragment", raw_target,
                            f"Fragment '#{frag}' points into non-text file '{target_path.name}'."
                        ))
                        continue
                    anchors = anchor_cache.get(target_path)
                    if anchors is None:
                        anchors = extract_anchors(target_path.read_text(encoding="utf-8", errors="replace"))
                        anchor_cache[target_path] = anchors
                    if frag_decoded not in anchors:
                        sugg = closest_anchor(frag_decoded, anchors)
                        issues.append(LinkIssue(
                            rel_file, ln, "broken_anchor", raw_target,
                            f"Anchor '#{frag}' not found in '{target_path.name}'.",
                            suggestion=f"#{sugg}" if sugg else None,
                        ))

    return {
        "files_scanned": len(md_files),
        "links_checked": links_checked,
        "issue_count": len(issues),
        "issues": [asdict(i) for i in issues],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Offline Markdown link & GitHub heading anchor doctor")
    parser.add_argument("root", type=Path, help="Directory to scan for Markdown files")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    rep = audit_directory(args.root)
    if args.format == "json":
        print(json.dumps(rep, indent=2, ensure_ascii=False))
    else:
        print(f"Scanned {rep['files_scanned']} files, checked {rep['links_checked']} local links, found {rep['issue_count']} issues.")
        for iss in rep["issues"]:
            extra = f" (did you mean '{iss['suggestion']}'?)" if iss["suggestion"] else ""
            print(f"  {iss['file']}:{iss['line']} [{iss['kind']}] {iss['target']} -> {iss['message']}{extra}")
    return 1 if rep["issue_count"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
