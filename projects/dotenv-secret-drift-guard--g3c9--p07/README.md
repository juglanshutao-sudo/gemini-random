# P07 · Dotenv Schema Drift & Secret Leak Guard CLI

- **Batch**: `20261230-g3c9` | **Category**: `C` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Real-Demand CLI
- **Independent Review**: 1 independent reviewer (Real-Demand CLI Adversarial Audit)
- **Visual Verification**: `not_applicable_cli`

## Overview
CLI guard that diffs `.env` against `.env.example` for missing/extra keys while scanning both files for structured API tokens and high-entropy secrets.

## Core Mechanism
Dual-layer detection combining regex token signatures (`SEC001`) with Shannon entropy analysis after stripping unquoted inline comments.

## Key Results & Verification
Grounded in `gitleaks#2104`, `trufflehog#3356`, and `trufflehog#4058`. Prevents accidental secret commits in both `.env` and `.env.example`.

## Quick Start & Tests
```bash
# Run tests
python3 -m unittest discover -s tests -v
```
Entry point: `src/dotenv_guard.py`

## Verified References
- https://github.com/dotenv-linter/dotenv-linter/issues
- https://github.com/gitleaks/gitleaks
- https://github.com/trufflesecurity/trufflehog

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
