# Review Log — P02 (`20270102-g53c`)

## Independent Adversarial Reviews (R1–R3)
- **R1 (Algorithm Correctness)**:
  - **[P2]** `mae_score` did not validate matching dimensions; `separable_approx_median` had weak behavioral assertions.
- **R2 (Benchmark Methodology)**:
  - **[P2]** Missing `mae_vs_exact` column to quantify separable approximation drift separately from denoising error vs clean image; non-interleaved timing.
- **R3 (Visualization & Data Integrity)**:
  - **[P1]** Three exact algorithms overlap on the MAE subplot without an explanatory callout.

## V2 Remediation & Verification
- Added strict shape validation to `mae_score`, expanded `separable_approx_median` corner/impulse tests, and added `mae_vs_exact` to CSV/JSON output.
- Upgraded benchmark to 3x5 interleaved timing with `gc.disable()` and added `3 exact algos coincide (identical MAE)` callout; visually inspected `assets/benchmark.png`.
