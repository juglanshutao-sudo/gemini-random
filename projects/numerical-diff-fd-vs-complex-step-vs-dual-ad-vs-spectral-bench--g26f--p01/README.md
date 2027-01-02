# Numerical vs Complex-Step vs Dual-Number AD vs Chebyshev Spectral Differentiation Benchmark

**Batch**: `20261231-g26f` | **Slot**: `P01` | **Domain**: `F` | **Category**: `exploration` | **Status**: `V3`

## Overview
Reproducible benchmark comparing forward/central finite differences, Squire-Trapp complex-step differentiation, forward-mode dual-number AD, and Chebyshev spectral differentiation matrices across step sizes, polynomial degrees, and execution latency.

## Quick Start & Verification
```bash
python3 -m src.benchmark
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R1 (Fairness & Methodology), R2 (Math & Correctness), R3 (Visual & Statistical)

- Replaced pointwise relative error denominator (which blew up at x=0 where f3'(0)=0 on even N) with global L-infinity relative error ||d_num - d_true||_inf / ||d_true||_inf; log_cosine error now plunges to 7.94e-14 at N=40.
- Fixed apples-to-oranges timing scope for Chebyshev spectral differentiation: timed precomputed D24 matvec without oracle f_exact calls.
- Upgraded figure to 3-panel layout with floor-clamp disclosure (1e-17), unclipped y-axis, non-overlapping legends, and median +/- IQR latency bar chart.

## Verified References
- [Squire & Trapp (1998) — Using Complex Variables to Estimate Derivatives of Real Functions (SIAM Review)](https://epubs.siam.org/doi/10.1137/S003614459631241X)
- [Baydin et al. (2018) — Automatic Differentiation in Machine Learning: a Survey (JMLR)](https://jmlr.org/papers/v18/17-468.html)
- [Trefethen (2000) — Spectral Methods in MATLAB, Ch. 6: Chebyshev Differentiation Matrices](https://epubs.siam.org/doi/10.1137/1.9780898719598.ch6)
- [Wikipedia — Automatic differentiation](https://en.wikipedia.org/wiki/Automatic_differentiation)
