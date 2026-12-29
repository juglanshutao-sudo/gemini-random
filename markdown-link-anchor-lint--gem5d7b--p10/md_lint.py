#!/usr/bin/env python3
"""Markdown Internal Link, Heading Anchor & Code-Fence Linter CLI (V3 hardened)."""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Set, Tuple
from urllib.parse import unquote


def github_slug(heading: str) -> str:
    """GitHub-compatible heading anchor slugifier (preserves hyphen runs from removed punctuation)."""
    s = heading.strip().lower()
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"[^\w\s-]", "", s)
    return s.replace(" ", "-")


def strip_inline_code(line: str) -> str:
    return re.sub(r"(`+)(?:(?!\1).)*\1", "", line)


def _iter_non_fenced_lines(text: str):
    in_fence = False
    fence_char = ""
    fence_len = 0
    lines = text.splitlines()
    out = []
    for idx, line in enumerate(lines, 1):
        m_fence = re.match(r"^\s*(`{3,}|~{3,})", line)
        if m_fence:
            tok = m_fence.group(1)
            if not in_fence:
                in_fence = True
                fence_char = tok[0]
                fence_len = len(tok)
            elif tok[0] == fence_char and len(tok) >= fence_len:
                in_fence = False
            continue
        if not in_fence:
            out.append((idx, line))
    return out, in_fence


def extract_anchors(text: str) -> Tuple[Set[str], List[Tuple[int, str]], bool]:
    anchors: Set[str] = set()
    counts: Dict[str, int] = {}
    dups: List[Tuple[int, str]] = []
    non_fenced, unclosed = _iter_non_fenced_lines(text)
    for idx, line in non_fenced:
        m_h = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)
        if m_h:
            base = github_slug(m_h.group(1))
            if base in counts:
                counts[base] += 1
                slug = f"{base}-{counts[base]}"
                dups.append((idx, base))
            else:
                counts[base] = 0
                slug = base
            anchors.add(slug)
    return anchors, dups, unclosed


def scan_inline_links(line: str) -> List[Tuple[str, str, str]]:
    """Balanced-parenthesis scanner supporting <...> destinations and nested parens."""
    results: List[Tuple[str, str, str]] = []
    i, n = 0, len(line)
    while i < n:
        is_img = ""
        if line[i] == "!" and i + 1 < n and line[i + 1] == "[":
            is_img = "!"
            i += 1
        if line[i] == "[":
            close_b = line.find("]", i + 1)
            if close_b != -1 and close_b + 1 < n and line[close_b + 1] == "(":
                alt = line[i + 1 : close_b]
                j = close_b + 2
                while j < n and line[j].isspace():
                    j += 1
                if j < n and line[j] == "<":
                    end_ang = line.find(">", j + 1)
                    if end_ang != -1:
                        target = line[j + 1 : end_ang].strip()
                        close_p = line.find(")", end_ang + 1)
                        if close_p != -1:
                            results.append((is_img, alt, target))
                            i = close_p + 1
                            continue
                depth = 1
                start_t = j
                while j < n and depth > 0:
                    if line[j] == "(":
                        depth += 1
                    elif line[j] == ")":
                        depth -= 1
                        if depth == 0:
                            break
                    j += 1
                if depth == 0:
                    raw_dest = line[start_t:j].strip()
                    # Strip optional title ("..." or '...')
                    m_title = re.match(r'^(.+?)\s+(?:"[^"]*"|\'[^\']*\')\s*$', raw_dest)
                    target = m_title.group(1).strip() if m_title else raw_dest
                    results.append((is_img, alt, target))
                    i = j + 1
                    continue
        i += 1
    return results


def _validate_target(target: str, path: Path, idx: int, anchors: Set[str], anchor_cache: Dict[Path, Set[str]], findings: List[Dict]):
    if not target or target.startswith(("http://", "https://", "mailto:", "tel:")):
        return
    if re.match(r"^[A-Za-z]:[\\/]", target):
        findings.append({"rule": "MD006", "severity": "MEDIUM", "line": idx, "message": f"Non-portable Windows absolute path '{target}'."})
        return
    if target.startswith("#"):
        frag = unquote(target[1:]).lower()
        if frag not in anchors:
            findings.append({"rule": "MD004", "severity": "HIGH", "line": idx, "message": f"Broken same-file anchor link '{target}'."})
        return
    file_part, _, frag = target.partition("#")
    file_part = unquote(file_part.split("?", 1)[0])
    frag = unquote(frag)
    if not file_part:
        return
    target_path = (path.parent / file_part).resolve()
    if not target_path.exists():
        findings.append({"rule": "MD005", "severity": "HIGH", "line": idx, "message": f"Broken relative link target '{file_part}'."})
    elif frag and target_path.suffix.lower() == ".md":
        if target_path not in anchor_cache:
            t_anchors, _, _ = extract_anchors(target_path.read_text(encoding="utf-8"))
            anchor_cache[target_path] = t_anchors
        if frag.lower() not in anchor_cache[target_path]:
            findings.append({"rule": "MD004", "severity": "HIGH", "line": idx, "message": f"Broken cross-file anchor '{target}'."})


def lint_markdown_file(path: Path, anchor_cache: Dict[Path, Set[str]]) -> List[Dict]:
    text = path.read_text(encoding="utf-8")
    findings: List[Dict] = []
    anchors, dups, unclosed = extract_anchors(text)
    anchor_cache[path.resolve()] = anchors

    if unclosed:
        findings.append({"rule": "MD001", "severity": "HIGH", "line": len(text.splitlines()), "message": "Unclosed fenced code block detected."})
    for lno, slug in dups:
        findings.append({"rule": "MD002", "severity": "LOW", "line": lno, "message": f"Duplicate heading slug '#{slug}'."})

    non_fenced, _ = _iter_non_fenced_lines(text)
    ref_re = re.compile(r"^\s{0,3}\[([^\]]+)\]:\s*<?([^\s>]+)>?")
    for idx, line in non_fenced:
        m_ref = ref_re.match(line)
        if m_ref:
            _validate_target(m_ref.group(2), path, idx, anchors, anchor_cache, findings)
            continue
        clean = strip_inline_code(line)
        for is_img, alt, target in scan_inline_links(clean):
            if is_img == "!" and not alt.strip():
                findings.append({"rule": "MD003", "severity": "MEDIUM", "line": idx, "message": f"Image '{target}' is missing alt text."})
            _validate_target(target, path, idx, anchors, anchor_cache, findings)
    return findings


def run_self_tests() -> int:
    assert github_slug("C++ & Python: What's New?") == "c--python-whats-new"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "dir with space").mkdir()
        (root / "dir with space" / "file(1).md").write_text("# Target Section\n", encoding="utf-8")
        (root / "guide.md").write_text("# Setup Guide\n\n## Install Steps\n", encoding="utf-8")
        (root / "README.md").write_text(
            "# C++ & Python: What's New?\n\n"
            "See [self](#c--python-whats-new), [qs](guide.md?v=1#install-steps), "
            "[enc](dir%20with%20space/file%281%29.md#target-section), "
            "[bad](guide.md#missing-sec), [missing](nope.md), [local](#does-not-exist).\n"
            "![](logo.png)\n"
            "[badref]: missing-ref.md\n"
            "```markdown\n[ignored](missing-in-code.md)\n```\n",
            encoding="utf-8",
        )
        cache: Dict[Path, Set[str]] = {}
        f = lint_markdown_file(root / "README.md", cache)
        rules = [x["rule"] for x in f]
        assert rules.count("MD004") == 2, f"Expected 2 broken anchors, got {f}"
        assert rules.count("MD005") == 3, f"Expected 3 broken relative files (nope.md, logo.png, missing-ref.md), got {f}"
        assert rules.count("MD003") == 1, f"Expected 1 missing alt text, got {f}"
        assert all("missing-in-code" not in x["message"] for x in f)

        (root / "clean.md").write_text("# Clean Doc\n\nJump to [Clean Doc](#clean-doc) or [Guide](guide.md#setup-guide).\n", encoding="utf-8")
        assert lint_markdown_file(root / "clean.md", cache) == []
    print("md_lint self-test: 3/3 PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Lint Markdown internal links, heading anchors & code fences.")
    ap.add_argument("files", nargs="*")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    cache: Dict[Path, Set[str]] = {}
    out = []
    for f in args.files:
        p = Path(f)
        for item in lint_markdown_file(p, cache):
            item["file"] = f
            out.append(item)
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        for item in out:
            print(f"[{item['severity']}] {item['rule']} {item['file']}:L{item['line']}: {item['message']}")
    return 1 if any(x["severity"] in {"CRITICAL", "HIGH"} for x in out) else 0


if __name__ == "__main__":
    sys.exit(main())
