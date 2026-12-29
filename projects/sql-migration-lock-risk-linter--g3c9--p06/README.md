# P06 · PostgreSQL Migration Lock-Risk Linter CLI

- **Batch**: `20261230-g3c9` | **Category**: `C` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Real-Demand CLI
- **Independent Review**: 1 independent reviewer (Real-Demand CLI Adversarial Audit)
- **Visual Verification**: `not_applicable_cli`

## Overview
Zero-dependency PostgreSQL DDL migration linter detecting ACCESS EXCLUSIVE lock hazards, non-concurrent index builds, missing/zero `lock_timeout`, and unsafe table rewrites.

## Core Mechanism
Line-preserving comment & tagged dollar-quote lexer with top-level comma splitter for multi-action `ALTER TABLE` statements.

## Key Results & Verification
Grounded in `squawk#331`, `strong_migrations#300`, and `squawk#528`. Detects lock-escalation pitfalls before production deployment.

## Quick Start & Tests
```bash
# Run tests
python3 -m unittest discover -s tests -v
```
Entry point: `src/sql_lock_linter.py`

## Verified References
- https://github.com/sbdchd/squawk
- https://github.com/ankane/strong_migrations
- https://github.com/sqlfluff/sqlfluff

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
