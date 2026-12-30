# Function Approximation Benchmark: Taylor vs Robust Padé vs Chebyshev vs Floater-Hormann

> Batch `20261231-g25e` · Slot `P01` · Domain `F` · Category `exploration` · Stage `V3`

## Overview
Head-to-head numerical approximation benchmark comparing Taylor series, SVD rank-reduced Padé [N/2,N/2], Chebyshev-Lobatto projection, and vectorized Floater-Hormann barycentric rational interpolation across entire, Runge rational, near-pole, and branch-point regimes on [-1, 1].

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
python3 src/benchmark.py  # regenerates data/metrics.json & assets/benchmark.png
```

## Benchmark Visualization
![Benchmark Chart](assets/benchmark.png)

## V2 Adversarial Review Highlights

- Replaced Cauchy-circle FFT Taylor coefficients (which suffered 1e11 roundoff amplification at deg=12) with exact power-series arithmetic and SVD rank-reduced Padé fitting.
- Fixed division-by-zero bug in eval_pade for negative tiny denominators (-1e-12 < den < 0).
- Vectorized Floater-Hormann barycentric evaluation in NumPy (eliminating ~100x Python loop overhead) and added 50-repeat warmed-up median/IQR timing.
- Added branch-point singularity regime sqrt(1.05 + x) and standardized mathtext labels & major gridlines across all 4 subplots.

## Authoritative References

- [Padé approximant — Wikipedia](https://en.wikipedia.org/wiki/Pad%C3%A9_approximant)
- [Baker & Graves-Morris (1996/2009), Padé Approximants (2nd ed., Cambridge)](https://www.cambridge.org/core/books/pade-approximants/A98B8DD2AFC0AF094EB6BF96C5C77A06)
- [Trefethen (2019), Approximation Theory and Approximation Practice (SIAM)](https://epubs.siam.org/doi/book/10.1137/1.9781611975949)
- [Floater & Hormann (2007), Barycentric rational interpolation with no poles (Numerische Mathematik)](https://www.inf.usi.ch/hormann/papers/Floater.2007.BRI.pdf)
