# Symmetric Eigenvalue Solvers Benchmark (Power Iteration vs LU Shift-Invert vs RQI vs Wilkinson QR)

- **Batch / Slot**: `20261231-g30t` / `P04`
- **Category**: `F` (Exploration R&D)
- **Stage**: `V3` (Verified)
- **Entry Point**: `src/benchmark.py`

## Overview

Controlled 10-seed symmetric eigenvalue benchmark (n=40, tol=1e-10) comparing Power Iteration, cached-LU Shift-Invert, Rayleigh Quotient Iteration (RQI), and Householder-tridiagonalized Wilkinson-shift QR across well-separated, tight-gap (0.98), clustered top-4, and Wilkinson W_31 matrices.

## Core Mechanism

Cached SciPy LU factorization in Shift-Invert, cubic-convergent RQI with true residual verification, Householder tridiagonalization + Wilkinson-shift implicit QR, target-eigenvalue hit-rate tracking, and BLAS-warmed wall-clock timing.

## Reference Projects & Gap Analysis

- https://github.com/ammahmoudi/Iterative-Methods-for-Eigenvalue-Problem
- https://github.com/denizd1/numethods
- https://github.com/Roshan818/EigenValue_Algorithm

**Gap Analysis**: Educational eigenvalue repos typically implement unfactored Shift-Invert and omit target-hit-rate diagnostics on clustered spectra where RQI jumps to unintended eigenpairs. This benchmark measures both convergence speed and target fidelity alongside full-spectrum Wilkinson QR.

## Benchmark Visualization

![Benchmark Results](assets/benchmark.png)

## Key Verified Results

- **Well-Separated (gap=0.70)**: RQI converges in **4.2 iters** (**0.171 ms**, 100% hit), LU Shift-Invert in **8.4 iters** (**0.232 ms**, 100% hit), Power Iter in **66.5 iters** (0.619 ms), Wilkinson QR (all 40 eigs) in **77.6 iters** (5.294 ms, 0.132 ms/eig).
- **Tight Gap (|λ2/λ1|=0.98)**: Power Iter hits the **500-iter cap** (4.328 ms); LU Shift-Invert hits 100% target in **25.2 iters** (**0.459 ms**); RQI takes **5.2 iters** (**0.188 ms**) but drops to **60% target hit rate**.
- **Clustered Top-4 Spectrum**: RQI converges in **5.8 iters** but only hits the dominant target **10%** of the time (jumping to adjacent cluster eigenpairs), whereas LU Shift-Invert achieves **100% target hit** in **47.3 iters** (0.812 ms).
- **Wilkinson W_31**: RQI (**4.3 iters**, 0.150 ms) and Shift-Invert (**12.3 iters**, 0.252 ms) both hit 100% target vs Power Iter (230.8 iters, 2.113 ms).

## V0–V3 Iteration Summary

- **V0**: Registered slot `P04` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)) followed by targeted fixes: Cached LU factorization in Shift-Invert (5× speedup), unified tol=1e-10 across all solvers, added target_hit_rate tracking (exposing RQI's 0.10 hit rate on clustered spectra), fixed RQI exact-shift residual & nullspace NaN & QR symmetry drift, added BLAS warmup, hatched max_iter=500 caps, and eliminated legend overlaps in Panels B & D.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
