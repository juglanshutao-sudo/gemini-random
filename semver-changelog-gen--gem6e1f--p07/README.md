# SemVer & Conventional Commits Changelog Generator CLI (`P07`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `C`
- **Entrypoint**: `semver_gen.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Zero-dependency Conventional Commits parser, SemVer 2.0.0 next-version calculator (supporting 0.x pre-1.0 rules, prerelease/build tags, and multi-line BREAKING CHANGE footers), and Keep-a-Changelog Markdown renderer.

## Real-Demand Evidence
Open-source and internal release pipelines rely on deterministic Conventional Commits parsing to automate SemVer bumps and changelogs without pulling heavy Node.js semantic-release dependency trees.

## V2 → V3 Independent Review & Hardening
Reviewer B caught CLI .splitlines() breaking multi-line BREAKING CHANGE footers, non-CC BREAKING-CHANGE hyphen footers missed, and SemVer prerelease/build metadata rejected; all fixed in V3 with split_commit_blocks() and updated regexes (3/3 tests PASS).

## References
- [Conventional Commits 1.0.0 Specification](https://www.conventionalcommits.org/en/v1.0.0/)
- [Semantic Versioning 2.0.0](https://semver.org/)
- [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/)
