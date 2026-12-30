# GCRA (Generic Cell Rate Algorithm) & Token Bucket Rate Limiter Engine

- **Batch / Slot**: `20261231-g29r` / `P15`
- **Category**: `G` (Interactive / Systems)
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/rate_limiter.py`

## Overview

Dual deterministic rate-limiting engine implementing both GCRA (virtual scheduling / TAT) and continuous Token Bucket with exact retry-after calculation, unsatisfiable-cost handling, and monotonic clock enforcement.

## Core Mechanism

O(1) per-key TAT virtual scheduling (allow_at = base + inc - tau) and fractional token refill with float-tolerance clamping, (False, inf) unsatisfiable cost semantics, and monotonic clock guard.

## Key V2 Adversarial Review Remediations

Fixed V1 GCRA burst off-by-one, returned (False, inf) for unsatisfiable cost > burst/capacity, rejected non-monotonic clock regression & bool inputs, and clamped negative token balance.

## Verified Reference Projects & Gap Analysis

- https://github.com/throttled/throttled
- https://github.com/throttled/throttled/releases
- https://github.com/andrewmcodes/awesome-stars/blob/main/README.md

**Gap Addressed**: Built as a self-contained, zero-ambiguity, strictly validated implementation with automated unit tests and independent adversarial review remediation logs.

## Verification

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
