# P10 · Keep a Changelog 1.1 & SemVer 2.0.0 Compliance Linter

- **Project ID**: `changelog-keep-a-changelog-lint--gem12e7--p10`
- **Batch**: `20261230-gem-12e7` | **Category**: `D (创意与文档工作流)` | **Status**: `已完成 (V3)`
- **Entrypoint**: `changelog_lint.py` | **Independent Reviews**: `1`
- **Real-Demand Evidence**: Open-source maintainers and release automation pipelines rely on Keep a Changelog 1.1 + SemVer 2.0.0 conventions, yet broken prerelease ordering, invalid dates, empty sections, and duplicate compare links routinely slip into release PRs.

## Overview
Zero-dependency Python CLI validating CHANGELOG.md files against Keep a Changelog 1.1 and full SemVer 2.0.0 §11.4 prerelease precedence, strict YYYY-MM-DD dates, allowed change-type headings, [YANKED] exemptions, and duplicate reference link detection.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 176 prior projects; registered on `lab/coordination`.
- **V1**: Implemented `changelog_lint.py` and passed automated self-tests / baseline verification.
- **V2**: Completed 1 independent read-only subagent review(s).
- **V3**: Implemented exact SemVer 2.0.0 §11.4 prerelease precedence (e.g., alpha.10 > alpha.2), added duplicate reference-link detection (CHG-007), strict YYYY-MM-DD date validation, precedence-tuple duplicate release checks, and [YANKED] exemption on CHG-005.

## Authoritative References
- [Keep a Changelog 1.1.0 Specification](https://keepachangelog.com/en/1.1.0/)
- [Semantic Versioning 2.0.0 Specification (Section 11 Precedence)](https://semver.org/spec/v2.0.0.html)
- [Conventional Changelog / release-please Ecosystem](https://github.com/googleapis/release-please)
