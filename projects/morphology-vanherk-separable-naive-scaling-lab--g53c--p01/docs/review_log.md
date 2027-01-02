# Review Log — P01 (`20270102-g53c`)

## Independent Adversarial Reviews (R1–R3)
- **R1 (Algorithm Correctness)**:
  - **[P0]** `_dilate_1d_vanherk` used `if k >= n:` instead of `if radius >= n - 1:`, producing 646/646 mismatches whenever `(n - 1) / 2 <= r < n - 1` (e.g., `n=10, r=5`).
  - **[P2]** `10**400` raised `OverflowError` in float conversion / sentinel handling.
- **R2 (Benchmark Methodology)**:
  - **[P1]** Sequential non-interleaved runs caused ~2x bimodal timing jitter; validation ran inside the timed loop.
- **R3 (Visualization & Data Integrity)**:
  - **[P1]** Missing exactness annotation (`max_abs_err = 0.0`) on speedup subplot and missing `gc_disabled` in `meta`.

## V2 Remediation & Verification
- Replaced `if k >= n:` with `if radius >= n - 1:` in `_dilate_1d_vanherk` and added full edge-case regression tests covering `r in [0, 1, n//2, n-2, n-1, n+2]` and arbitrary-precision integers.
- Switched benchmark to 3-seed x 5-round interleaved timing with `gc.disable()`, adaptive `reps`, and pre-timing validation.
- Added `All 4 exact (max_abs_err = 0.0)` annotation and `gc_disabled: true` metadata; visually inspected `assets/benchmark.png` (zero overlap, clean log axes).
