# Ill-Conditioned Optimization Lab: SGD+Mom vs AdamW vs Muon (NS-5) vs L-BFGS

- **Batch / Slot**: `20261230-g4d2` / `P04`
- **Category**: `E` (Exploration R&D)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/run_benchmark.py`
- **Independent Review**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Overview

Controlled non-convex matrix factorization benchmark comparing cosine-decayed SGD+Momentum, AdamW, Muon (Newton-Schulz-5 orthogonalized updates), and L-BFGS(m=10) at condition numbers 10 and 200 under an equal 250 oracle-evaluation budget.

## Core Mechanism

Frobenius-normalized target matrices (`||M||_F = 1.0`), matched cosine LR decay eliminating constant-LR oscillation floors, L-BFGS finite curvature guard + history reset + accepted-iterate logging across 3 seeds.

## Verified V2 Benchmark Results

| Condition # | Optimizer | Final Rel Loss `L(250)/L(0)` (3-seed mean) | Evals to `1e-4` | Wall-Clock (ms) |
| :--- | :--- | ---: | ---: | ---: |
| `cond=10` | SGD+Mom (cos) | `7.682e-05` | 98.0 | **3.24** |
| `cond=10` | AdamW (cos) | `8.597e-05` | 170.5 | 6.18 |
| `cond=10` | Muon (NS-5, cos) | `1.121e-09` | 105.0 | 21.07 |
| `cond=10` | L-BFGS (m=10) | **`1.098e-09`** | **42.7** | 26.07 |
| `cond=200` | SGD+Mom (cos) | `2.784e-05` | 86.0 | **5.90** |
| `cond=200` | AdamW (cos) | `4.810e-05` | 97.7 | 15.66 |
| `cond=200` | Muon (NS-5, cos) | **`7.252e-10`** | 94.0 | 40.67 |
| `cond=200` | L-BFGS (m=10) | `1.279e-06` | **29.0** | 16.61 |

**Key Finding:** With matched cosine decay, `Muon(NS-5,cos)` overcomes its V1 oscillation floor and reaches `7.252e-10` relative loss at `cond=200` (beating `AdamW` by >4 orders of magnitude and `L-BFGS` at 250 evals), while `L-BFGS` hits `1e-4` in the fewest oracle calls (29.0 evals).

## V2 Adversarial Review Fixes

- Normalized target matrix `||M||_F = 1.0` across condition numbers so initial loss scale is strictly comparable.
- Added matched cosine LR decay across `SGD+Mom`, `AdamW`, and `Muon(NS-5)`, eliminating Muon's V1 constant-LR oscillation floor.
- Hardened `run_lbfgs` with a finite curvature guard, history reset on non-descent directions, and accepted-iterate logging.
- Reported 3-seed mean relative loss `L(t)/L(0)` in scientific notation alongside evals-to-`1e-4` and wall-clock ms.

## How to Run & Verify

```bash
python3 src/run_benchmark.py && python3 -m unittest discover -s tests -v
```

## Verified References

- https://arxiv.org/abs/1711.05101
- https://github.com/KellerJordan/muon
- https://www.semanticscholar.org/paper/On-the-limited-memory-BFGS-method-for-large-scale-Liu-Nocedal/1267fe36b5ece49a9d8f913eb67716a040bbcced
- https://github.com/google-deepmind/optax/blob/main/optax/_src/alias.py
