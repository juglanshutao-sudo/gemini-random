# Row-Action Projection Solvers Benchmark (Cyclic vs Randomized vs Block Kaczmarz vs Relaxed Cimmino)

**Batch**: `20261231-g31u` | **Slot**: `P04` | **Category**: `F` | **Stage**: `V3`

## Overview
Multi-seed benchmark comparing Cyclic Kaczmarz, Strohmer-Vershynin Randomized Kaczmarz, Block Kaczmarz (b=8), and spectrally calibrated Relaxed Cimmino across Gaussian i.i.d., Coherent Rows, Heterogeneous Row Norms (10⁸ range), and Noisy Inconsistent systems.

## Core Mechanism
Spectrally calibrated Relaxed Cimmino (`ω=1.8/λ_max(P)`), full-partition Block Kaczmarz with scale-relative ridge regularization, scale-relative zero-row masking, minimum-norm `x_LS` ground truth with noise-floor reporting, and multi-seed block-size trade-off curves.

## Reference Projects & Gap Analysis
- https://github.com/EdwinYang7/kaczmarz-plusplus
- https://github.com/A2R-Lab/TAG-K
- https://github.com/eepperly/Randomized-Kaczmarz-with-Tail-Averaging

**Gap Analysis**: Individual Kaczmarz research repos focus on specialized randomized variants without comparing deterministic cyclic, block-projection, and relaxed simultaneous-projection (Cimmino) baselines across coherent, ill-scaled, and inconsistent noise-floor regimes.

## Benchmark Visualization (V2 Verified)

![Benchmark Results](assets/benchmark.png)

## Verified V2 Results & Testing
- **Gaussian i.i.d. (tol=1e-6, 6 seeds)**: `Block (b=8)` **7.8 sweeps**, `Cyclic` **8.7**, `Randomized` **11.7**, `Relaxed Cimmino` **53.7** (all 100% conv).
- **Coherent Rows**: Only `Block Kaczmarz (b=8)` converges (**8.7 sweeps**, `err_ls=3.38e-06`).
- **Noisy Inconsistent (floor=0.0068)**: `Relaxed Cimmino` achieves lowest LS error (**9.31e-04**) vs Kaczmarz variants (**6.76e-03–8.15e-03**).

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P04` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (3 independent reviewers (R1 Methodology & Fairness, R2 Math & Numerical, R3 Visual & Statistical)): Spectrally calibrated Relaxed Cimmino (now converges in 53.7 sweeps on Gaussian & Hetero instead of 0% in V1) and masked near-zero rows; fixed Block Kaczmarz to include final partial block and trace-scaled ridge; switched noisy ground truth to `x_LS` with noise floor `0.0068`; added combined twin-axis legend, 0-based y-axis, exact x-ticks, cap=200/DNC markers, and ±SD error bars.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `src/benchmark.py`
