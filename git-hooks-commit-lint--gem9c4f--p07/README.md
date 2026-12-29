# P07 — Offline Conventional Commits & Commit-Message Secret-Leak Linter CLI

- **Project ID**: `git-hooks-commit-lint--gem9c4f--p07`
- **Batch**: `20261230-gem-9c4f` | **Category**: `C` | **Status**: `已完成 (V3)`
- **Entrypoint**: `commit_lint.py` | **Independent Reviews**: `1`
- **Real-Demand Evidence**: Engineering teams running commit-msg Git hooks need deterministic offline enforcement of Conventional Commits 1.0.0 plus zero-bypass credential leak blocking for modern API keys before commits ever reach remotes.

## Overview
Zero-dependency commit-msg linter validating Conventional Commits 1.0.0 headers, WIP/fixup prefixes, blank body separation, and unconditional credential scanning (GitHub PAT, GitLab, Slack, GCP, AWS, OpenAI/Anthropic keys, private keys) even on Merge/Revert commits.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: Independent Reviewer B found a CRITICAL bug where early return on 'Merge '/'Revert "' commits bypassed CMT008 secret scanning, plus missing modern token patterns (sk-proj-, github_pat_, glpat-, xoxb-, AIza) and line-number shift after filtering '#' comments.
- **V3 (Fixes & Regression)**: Moved CMT008 secret scan ahead of Merge/Revert early return, added modern token regexes, and preserved 1-based original line numbers across '#' comment lines; self-test 5/5 PASS.

## Authoritative References
- [Conventional Commits 1.0.0 Specification](https://www.conventionalcommits.org/en/v1.0.0/)
- [Git Hooks Documentation (githooks)](https://git-scm.com/docs/githooks)
- [GitHub Secret Scanning Token Patterns](https://docs.github.com/en/code-security/secret-scanning/introduction/supported-secret-scanning-patterns)
