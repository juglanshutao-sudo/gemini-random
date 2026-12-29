# Speculative Decoding Rejection-Sampling & Speedup Simulator

- **Batch / Slot**: `20261230-g5e3` / `P14`
- **Category**: `E` (Interactive / AI / Systems)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `src/speculative_sim.py`
- **Visual Verification**: `not_applicable_cli`

## Overview

Exact Leviathan/Chen speculative decoding rejection-sampling simulator verifying lossless target-distribution equivalence (total variation distance) and theoretical vs empirical expected tokens and wall-clock speedup.

## Core Mechanism

Modified rejection sampling p_res = norm(max(0, p - q)), strict probability simplex validation _validate_probs(p, q), and Leviathan closed-form theoretical_speedup(beta, gamma, cost_ratio).

## Verified Results & Findings

At acceptance rate beta=0.9, draft length gamma=4, and draft-to-target cost ratio c=0.1: theoretical expected tokens = 4.0951, empirical = 4.1019, theoretical speedup = 2.9251x, and target-vs-speculative total variation distance = 0.00423.

## V2 Adversarial Review Remediation

- Added strict _validate_probs(p, q) checking non-negativity, finite values, matching vocabulary lengths, and unit sum.
- Added closed-form theoretical_speedup(beta, gamma, cost_ratio) and verified empirical match in results/metrics.json.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified References

- https://arxiv.org/abs/2211.17192
- https://arxiv.org/abs/2302.01318
- https://github.com/FasterDecoding/Medusa
