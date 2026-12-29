# GitHub Actions Workflow Security Linter CLI (`P05`)

- **Batch**: `20261230-gem-8a3c`
- **Category**: `C`
- **Entrypoint**: `actions_lint.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Zero-dependency Python CLI static security analyzer for GitHub Actions workflows detecting unpinned mutable action refs, pull_request_target pwn-request checkouts, untrusted expression injection in run: blocks, and write-all/missing GITHUB_TOKEN permissions.

## Real-Demand Evidence
Supply-chain attacks targeting GitHub Actions (e.g., tj-actions/changed-files tag mutation & pull_request_target script injection) drive strong demand for lightweight zero-dependency PR security linters in CI pipelines.

## V2 → V3 Independent Review & Hardening
Reviewer B caught 3 MAJOR bugs: comment false positives on pull_request_target, quoted/github.head_ref bypasses, missed job-level write-all, and multiline block scalar/compound expression misses; all fixed in V3 with regression tests (4/4 tests PASS).

## References
- [GitHub Security Lab — Keeping your GitHub Actions and workflows secure (Pwn Requests & Script Injection)](https://securitylab.github.com/resources/github-actions-preventing-pwn-requests/)
- [GitHub Docs — Security Hardening for GitHub Actions](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions)
- [zizmor / actionlint — Static Analysis for GitHub Actions Workflows](https://github.com/woodruffw/zizmor)
