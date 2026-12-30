#!/usr/bin/env python3
"""Offline Keep-a-Changelog (1.1.0) & SemVer (2.0.0) Release-Notes Linter CLI (P10, V3).

Audits CHANGELOG.md files for:
- CHG-001: Missing `## [Unreleased]` section
- CHG-002: Invalid SemVer release heading or non-YYYY-MM-DD ISO-8601 date
- CHG-003: Non-monotonic SemVer 2.0.0 §11.4 version ordering or duplicate precedence version
- CHG-004: Unknown change-type subheading (must be Added/Changed/Deprecated/Removed/Fixed/Security)
- CHG-005: Empty release section (no bullet items; [YANKED] releases exempted)
- CHG-006: Version heading missing corresponding `[ver]: https://...` reference link at bottom
- CHG-007: Duplicate bottom reference link definition
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path

VALID_TYPES = {"Added", "Changed", "Deprecated", "Removed", "Fixed", "Security"}
H2_RE = re.compile(r"^##\s+\[([^\]]+)\](?:\s*-\s*(\S+))?(?:\s+\[YANKED\])?\s*$", re.IGNORECASE)
H3_RE = re.compile(r"^###\s+(.+?)\s*$")
SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LINK_DEF_RE = re.compile(r"^\[([^\]]+)\]:\s*(\S+)\s*$")


def parse_semver(ver: str) -> tuple[int, int, int, int, tuple[tuple[int, int | str], ...]] | None:
    """Parse SemVer 2.0.0 precedence tuple per §11.4 (numeric < alphanumeric, numeric compared as int)."""
    m = SEMVER_RE.match(ver)
    if not m:
        return None
    pre = m.group(4)
    if not pre:
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)), 1, ())
    parts: list[tuple[int, int | str]] = []
    for tok in pre.split("."):
        if tok.isdigit():
            parts.append((0, int(tok)))
        else:
            parts.append((1, tok))
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), 0, tuple(parts))


def audit_changelog(text: str) -> list[dict]:
    findings: list[dict] = []
    lines = text.splitlines()
    link_defs: dict[str, str] = {}
    for lineno, ln in enumerate(lines, 1):
        lm = LINK_DEF_RE.match(ln.strip())
        if lm:
            key = lm.group(1).lower()
            if key in link_defs:
                findings.append({"rule": "CHG-007", "severity": "LOW", "line": lineno, "message": f"Duplicate reference link definition [{lm.group(1)}]"})
            link_defs[key] = lm.group(2)

    has_unreleased = False
    seen_semver: set[tuple] = set()
    prev_semver: tuple | None = None
    prev_ver_str = ""
    cur_section: str | None = None
    cur_bullets = 0
    cur_skip_empty = False

    def flush_section() -> None:
        if cur_section is not None and not cur_skip_empty and cur_bullets == 0:
            findings.append({"rule": "CHG-005", "severity": "MEDIUM", "message": f"Release [{cur_section}] has no bullet items"})

    for lineno, raw in enumerate(lines, 1):
        line = raw.rstrip()
        if line.startswith("## "):
            flush_section()
            m = H2_RE.match(line)
            if not m:
                findings.append({"rule": "CHG-002", "severity": "HIGH", "line": lineno, "message": f"Malformed release heading: {line}"})
                cur_section = None
                continue
            ver, date_str = m.group(1), m.group(2)
            is_yanked = "[yanked]" in line.lower()
            cur_section = ver
            cur_bullets = 0
            if ver.lower() == "unreleased":
                has_unreleased = True
                cur_skip_empty = True
                continue
            cur_skip_empty = is_yanked
            sv = parse_semver(ver)
            if sv is None:
                findings.append({"rule": "CHG-002", "severity": "HIGH", "line": lineno, "message": f"Invalid SemVer version: [{ver}]"})
            else:
                if sv in seen_semver:
                    findings.append({"rule": "CHG-003", "severity": "HIGH", "line": lineno, "message": f"Duplicate SemVer precedence version: [{ver}]"})
                seen_semver.add(sv)
                if prev_semver is not None and sv >= prev_semver:
                    findings.append({"rule": "CHG-003", "severity": "HIGH", "line": lineno, "message": f"Non-descending version order: [{ver}] after [{prev_ver_str}]"})
                prev_semver = sv
                prev_ver_str = ver
            if not date_str:
                findings.append({"rule": "CHG-002", "severity": "HIGH", "line": lineno, "message": f"Release [{ver}] missing ISO-8601 date"})
            elif not ISO_DATE_RE.match(date_str):
                findings.append({"rule": "CHG-002", "severity": "HIGH", "line": lineno, "message": f"Date '{date_str}' on [{ver}] must be YYYY-MM-DD"})
            else:
                try:
                    dt.date.fromisoformat(date_str)
                except ValueError:
                    findings.append({"rule": "CHG-002", "severity": "HIGH", "line": lineno, "message": f"Invalid calendar date '{date_str}' on [{ver}]"})
            if ver.lower() not in link_defs:
                findings.append({"rule": "CHG-006", "severity": "LOW", "line": lineno, "message": f"Missing bottom comparison link definition for [{ver}]"})
        elif line.startswith("### ") and cur_section is not None:
            hm = H3_RE.match(line)
            if hm and hm.group(1) not in VALID_TYPES:
                findings.append({"rule": "CHG-004", "severity": "MEDIUM", "line": lineno, "message": f"Non-standard change type '### {hm.group(1)}' (expected one of {sorted(VALID_TYPES)})"})
        elif cur_section is not None and line.lstrip().startswith(("- ", "* ")):
            cur_bullets += 1

    flush_section()
    if not has_unreleased:
        findings.append({"rule": "CHG-001", "severity": "MEDIUM", "message": "Missing required `## [Unreleased]` section"})
    return findings


def self_test() -> int:
    # Verify SemVer 2.0.0 §11.4 numeric prerelease ordering: alpha.10 > alpha.2
    assert parse_semver("1.0.0-alpha.10") > parse_semver("1.0.0-alpha.2")
    assert parse_semver("1.0.0-1") < parse_semver("1.0.0-alpha")

    bad = """# Changelog
## [1.0.0-alpha.2] - 20261340
### Stuff
## [1.0.0-alpha.10] - 2026-12-01
### Added
- Out-of-order prerelease

[1.0.0-alpha.10]: https://example.com/1
[1.0.0-alpha.10]: https://example.com/dup
"""
    rules_bad = {f["rule"] for f in audit_changelog(bad)}
    expected = {"CHG-001", "CHG-002", "CHG-003", "CHG-004", "CHG-005", "CHG-006", "CHG-007"}
    assert expected <= rules_bad, f"Missing rules: {expected - rules_bad}"

    good = """# Changelog
## [Unreleased]
### Added
- Upcoming feature

## [1.1.0] - 2026-12-30
### Added
- Added offline linter

## [1.0.0-alpha.10] - 2026-11-20
### Changed
- Beta polish

## [1.0.0-alpha.2] - 2026-11-15
### Security
- Initial prerelease

[unreleased]: https://example.com/compare/v1.1.0...HEAD
[1.1.0]: https://example.com/compare/v1.0.0-alpha.10...v1.1.0
[1.0.0-alpha.10]: https://example.com/compare/v1.0.0-alpha.2...v1.0.0-alpha.10
[1.0.0-alpha.2]: https://example.com/releases/tag/v1.0.0-alpha.2
"""
    assert audit_changelog(good) == [], f"Unexpected findings: {audit_changelog(good)}"
    print("changelog_lint self-test: 2/2 PASS (SemVer §11.4 alpha.10 > alpha.2, YYYY-MM-DD, duplicate links verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline Keep-a-Changelog & SemVer Linter")
    ap.add_argument("changelog", nargs="?", help="Path to CHANGELOG.md")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.changelog:
        ap.error("Provide changelog path or --self-test")
    findings = audit_changelog(Path(args.changelog).read_text(encoding="utf-8"))
    print(json.dumps({"finding_count": len(findings), "findings": findings}, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
