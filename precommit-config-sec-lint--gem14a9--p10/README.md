# .pre-commit-config.yaml Supply-Chain & Commit-SHA Pinning Auditor

- **Project ID**: `precommit-config-sec-lint--gem14a9--p10`
- **Batch**: `20261230-gem-14a9` | **Slot**: `P10` | **Category**: `D (物理仿真与开发工作流)`
- **Entrypoint**: `precommit_lint.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`
## Overview

Zero-dependency Python CLI auditing .pre-commit-config.yaml against 7 supply-chain rules (PRC-001..PRC-007): http:///git:// transport blocking, deprecated mirrors, mutable branch/tag or missing rev detection with indentation-aware scoping, local hook warnings, unpinned additional_dependencies, and case/.git-normalized repo deduplication.

## Real-Demand Evidence

Security-conscious engineering teams enforce immutable 40-char Git commit SHA pinning in .pre-commit-config.yaml (analogous to GitHub Actions SHA pinning) to prevent supply-chain tag-hijacking attacks across developer workstations and CI runners.

## V0 → V3 Iteration Log

- **V0**: Verified 0% overlap against 208 historical projects; registered claim on `lab/coordination`.
- **V1**: Built runnable `precommit_lint.py` prototype and passed initial unit/syntax verification.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Added indentation-aware repo-block scoping so nested args aren't misparsed as rev:, flagged remote repos missing rev:, blocked git:// URLs in PRC-001, added PRC-006 (local hook bypass) and PRC-007 (unpinned additional_dependencies), and normalized repo dedup by lowercase + stripping .git.

## Authoritative References

- [pre-commit Official Documentation — Configuration & Pinning](https://pre-commit.com/#plugins)
- [SLSA Supply-Chain Levels for Software Artifacts — Immutable Dependencies](https://slsa.dev/spec/v1.0/threats)
- [OpenSSF Scorecard — Pinned-Dependencies Check](https://github.com/ossf/scorecard/blob/main/docs/checks.md#pinned-dependencies)
