# Monotone & Shape-Preserving 1D Interpolation Benchmark (NaturalCubic / PCHIP / Akima / Makima)

- **Batch / Slot**: `20261231-g28q` / `P01`
- **Category**: `F` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/benchmark.py`

## Overview
Controlled 1D interpolation benchmark comparing Natural Cubic Spline, Fritsch-Carlson PCHIP, Akima, and Modified Akima (Makima) across smooth, step-sigmoid, and piecewise-ramp regimes.

## Core Mechanism
O(n) Thomas tridiagonal natural cubic solver, scaled harmonic-mean PCHIP, relative-tolerance Akima/Makima with local monotonicity violation audit and zoomed knee overshoot diagnostics.

## Key Empirical / Functional Findings
On SmoothSinExp (n=81), Akima reaches lowest RMSE (3.6e-6) vs NaturalCubic (1.49e-5), Makima (2.7e-5), and PCHIP (4.95e-5). On StepSigmoid (n=11) & PiecewiseRamp (n=21), PCHIP and Makima achieve 0.000 overshoot whereas Akima overshoots 0.051/0.019 and NaturalCubic overshoots 0.021/0.021.

## Benchmark Visual
![Benchmark Chart](assets/benchmark.png)

## Reference Projects & Gap Analysis
- https://github.com/scipy/scipy/blob/main/scipy/interpolate/_cubic.py
- https://github.com/vglazer/pchips
- https://github.com/sigma-py/quadpy

**Gap Analysis**: Compared against SciPy `_cubic.py`, `pchips`, and `quadpy`, this project isolates all four Hermite/cubic families under one unified O(n) implementation with explicit local monotonicity violation counting and knee-overshoot zoom diagnostics.

## Verification & Independent Review
- **Reviewers**: 3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)
- **Visual Verification**: `verified_via_view_file`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
