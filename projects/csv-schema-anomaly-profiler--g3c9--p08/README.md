# P08 · CSV Schema Inference & Anomaly Profiler CLI

- **Batch**: `20261230-g3c9` | **Category**: `C` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Real-Demand CLI
- **Independent Review**: 1 independent reviewer (Real-Demand CLI Adversarial Audit)
- **Visual Verification**: `not_applicable_cli`

## Overview
Zero-dependency CSV profiler inferring column types, null/sentinel ratios, jagged rows, and robust IQR/MAD numeric outliers.

## Core Mechanism
BOM-safe streaming CSV parser with sentinel exclusion (`-999`, `-9999`, `99999`) and inclusive quartile computation.

## Key Results & Verification
Grounded in `qsv#1258`, `frictionless-py#1754`, and `csvkit#1290`. Emits machine-readable JSON profiles and human-readable anomaly summaries.

## Quick Start & Tests
```bash
# Run tests
python3 -m unittest discover -s tests -v
```
Entry point: `src/csv_profiler.py`

## Verified References
- https://github.com/jqnatividad/qsv
- https://github.com/frictionlessdata/frictionless-py
- https://github.com/wireservice/csvkit

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
