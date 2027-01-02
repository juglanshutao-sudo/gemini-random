# Review Log — P02 2D Convex Hull 4-Algorithm Scaling Lab

## Independent Adversarial Reviews
- **R1 (Algorithm Correctness)**:
  - [P1] `(dx)**2 + (dy)**2` raised `OverflowError` on valid IEEE-754 floats around `1e155`.
  - [P1] Near-collinear `1e12` float coordinates caused 4/100 cross-algorithm hull disagreements due to float cancellation in `cross()`.
- **R2 (Benchmark Methodology)**:
  - [P0] `circle_perimeter` generator was deterministic and identical across all 5 seeds, collapsing IQR variance artificially.
  - [P1] `repeats=2` and correctness checked only on `instances[0]`.
- **R3 (Visualization & Data Integrity)**:
  - [Verified] 0 CSV-to-JSON discrepancies and 0 quartile ordering violations.
  - [P1] Linear x-axis crowded `100` and `300` ticks and overlapped lower-bound curves.

## V2 Remediation & Verification
- Switched distance tie-breaking to `math.hypot` and upgraded `cross()` to exact `fractions.Fraction` fallback when float cancellation risk is detected (verified 100/100 exact agreement on `1e12` near-collinear and `1e155` extreme-scale tests).
- Added seed-dependent random phase/angular permutation to `circle_perimeter` so all 5 seeds are distinct while preserving `h = n`.
- Upgraded benchmark to `repeats=5`, all-5-instance hull equality verification, log-scale x-axis, and distinct linestyles; visually verified `assets/benchmark.png` via `view_file` (58 CSV rows).
