# 1D Derivative-Free Optimization Benchmark: Golden-Section vs Fibonacci vs Brent Parabolic vs 1D Nelder-Mead

- **Batch / Slot**: `20261231-g33w` / `P03`
- **Category**: `F` (Exploration R&D)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Multi-seed 1D derivative-free optimization benchmark comparing evaluation efficiency and precision across smooth, non-smooth kinked (`|x-x*|`), boundary-adjacent, and skewed exponential objectives.

## Verified Results & Verification Notes

V2 tol=1e-8 results (10 seeds): `BrentParabolic` achieves `4.60x` fewer evals than `GoldenSection` on `Smooth_Quadratic` (`10` vs `46` fevals) and `3.83x` on `Skewed_Exp` (`12` vs `46`), but drops to `1.59x` (`29` fevals) on non-smooth `Kinked_Abs` where parabolic interpolation falls back to golden-section steps.

## Benchmark Visualization (V2)

![Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis

- [mike-gimelfarb/bboptpy](https://github.com/mike-gimelfarb/bboptpy) — General black-box optimization library without side-by-side paired-seed 1D bracketing vs simplex ablation on kinked/boundary regimes.
- [indrag49 Numerical Optimization Ch.3](https://indrag49.github.io/Numerical-Optimization/solving-one-dimensional-optimization-problems.html) — Educational notebook lacking multi-seed tolerance sweeps, paired-seed IQR ratios, and Nelder-Mead boundary-clamping regression tests.
- [denizd1/numethods tutorial10_bvp_optimization.ipynb](https://github.com/denizd1/numethods/blob/main/tutorials/tutorial10_bvp_optimization.ipynb) — Compares GoldenSection vs Brent on a single smooth function without Fibonacci, 1D Nelder-Mead, or C0 non-smooth kinked stress tests.

## V2 Adversarial Review Remediations

Reviewed by: R1 (Methodology & Benchmark Fairness), R2 (Mathematical & Numerical Correctness), R3 (Visual & Statistical Verification).

- R1: Added hostile `Kinked_Abs` (C0 non-smooth) and `Boundary_Near` regimes, harmonized `tol_sweep` to 10 seeds with full raw CSV logging, and reported paired-seed median + IQR of `fevals(GoldenSection)/fevals(Brent)`.
- R2: Fixed `nelder_mead_1d` premature boundary collapse (verified on `(x - 0.02)^2` on `[0, 1]`), added `a < b` & `tol > 0` validation across all 4 solvers, fixed `fibonacci_search` `b - a <= tol` negative-index wraparound, and parameterized Brent's `abs_floor = min(1e-11, 0.1*tol)`.
- R3: Fixed matplotlib `set_xticklabels` UserWarning in Panel D via `set_xticks`, overlaid jittered seed points in Panel A, added `iqr_x_err` dot+IQR plot in Panel B, added IQR bands to Panel C, and labeled `tol=1e-8` & `1x parity` lines.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
