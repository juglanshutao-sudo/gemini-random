# Black-Box Optimization Lab: LHS-Random vs GP-EI vs TPE vs CMA-ES

- **Batch**: `20261230-g7h5` | **Slot**: `P04` | **Category**: `E`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/run_benchmark.py`
- **Reviewers**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Summary
10-seed fixed-budget (T=60) continuous black-box optimization benchmark comparing LHS-Random, Matern-5/2 GP-EI (no oracle noise), prior-regularized TPE, and canonical CSA+rank-1+rank-mu CMA-ES on Branin-2D, Rosenbrock-4D, and Noisy-Ackley-3D.

## Core Mechanism
Posterior-mean GP-EI incumbent without oracle noise leakage, Bergstra/Optuna uniform-prior TPE with matched 256-candidate budget, full CSA + rank-1 + rank-mu CMA-ES, and median/IQR + mean+/-SE reporting.

## Verified V2/V3 Benchmark & Test Results
10 seeds (T=60): Branin-2D median regret GP-EI 0.023, CMA-ES 0.155, LHS 0.331, TPE 1.082; Rosenbrock-4D GP-EI 6.183, CMA-ES 18.491, LHS 38.618, TPE 117.176; Noisy-Ackley-3D (sigma=0.15) GP-EI 0.610, CMA-ES 2.064, LHS 2.989, TPE 4.183.

## Verified References
- https://arxiv.org/pdf/1912.05686
- https://arxiv.org/abs/2304.11127
- https://arxiv.org/pdf/1604.00772
- https://github.com/optuna/optuna
- https://github.com/uber/bayesmark
