# P09 · Cron Schedule Collision & Thundering-Herd Auditor CLI

- **Batch**: `20261230-g3c9` | **Category**: `C` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Real-Demand CLI
- **Independent Review**: 1 independent reviewer (Real-Demand CLI Adversarial Audit)
- **Visual Verification**: `not_applicable_cli`

## Overview
Crontab analyzer that expands schedules over a configurable horizon, detects minute-level thundering-herd collisions, and suggests collision-free staggered jitter offsets.

## Core Mechanism
Full 5-field cron + `@macro` + month/weekday name parser with minute-bucket collision histogram and unique modulo-safe jitter assignment.

## Key Results & Verification
Grounded in `croniter#56`, `croniter#191`, and `cronsim#9`. Eliminates midnight/top-of-hour cron storms.

## Quick Start & Tests
```bash
# Run tests
python3 -m unittest discover -s tests -v
```
Entry point: `src/cron_auditor.py`

## Verified References
- https://github.com/pallets-eco/croniter
- https://github.com/robfig/cron
- https://github.com/cuu508/cronsim

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
