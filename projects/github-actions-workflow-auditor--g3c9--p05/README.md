# P05 · GitHub Actions Workflow Security & Pinning Auditor CLI

- **Batch**: `20261230-g3c9` | **Category**: `C` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Real-Demand CLI
- **Independent Review**: 1 independent reviewer (Real-Demand CLI Adversarial Audit)
- **Visual Verification**: `not_applicable_cli`

## Overview
Zero-dependency static security auditor for GitHub Actions YAML workflows checking SHA pinning, script injection, pull_request_target checkout hazards, and overly broad permissions.

## Core Mechanism
Dynamic indentation-aware YAML scanner detecting compound `${{ ... github.event.* }}` injections, block-scalar `|-2` scripts, scoped `on: pull_request_target` hazards, and unpinned `uses:` tags.

## Key Results & Verification
Grounded in real 2025–2026 issues (`actionlint#559`, `actionlint#693`, `zizmor#458`). Produces deterministic JSON/text findings with line numbers and severity.

## Quick Start & Tests
```bash
# Run tests
python3 -m unittest discover -s tests -v
```
Entry point: `src/gha_auditor.py`

## Verified References
- https://github.com/rhysd/actionlint
- https://github.com/zizmorcore/zizmor
- https://github.com/suzuki-shunsuke/pinact

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
