# Review & Remediation Log — P02 (20270102-g52b)

## Independent Adversarial Reviews (R1–R3)
- **R1 (Algorithm Correctness)**:
  - **[P1/P2]** `NaN` and `bool` elements silently mis-partitioned; comparison counter missed pivot-selection comparisons in Median-of-3 and BFPRT insertion sorts.
- **R2 (Benchmark Methodology)** & **R3 (Visualization & Data Integrity)**:
  - **[P0]** Timsort reported a fabricated constant `comps_per_n = 1.0` instead of honest `null` / `N/A` (C Timsort does not expose internal comparisons).
  - **[P1]** Sub-millisecond timing noise and awkward scientific tick labels on comparison panels.

## V2 Remediation & Verification
- Added strict rejection of `NaN`, `Inf`, and `bool` elements; instrumented all comparison operations accurately across Quickselect and BFPRT.
- Replaced Timsort's synthetic comparison count with `None`/empty CSV cell and labeled legend `"Timsort + Index (C, runtime only)"` with Y-axis `"Exact Comparisons / N (Timsort N/A)"`.
- Upgraded benchmark harness with `gc.disable()` + adaptive inner batching and clean decimal/log tick formatting.
- Visually verified V2 `assets/benchmark.png` via `view_file` (zero overlapping labels, clear quadratic vs O(N) separation).
