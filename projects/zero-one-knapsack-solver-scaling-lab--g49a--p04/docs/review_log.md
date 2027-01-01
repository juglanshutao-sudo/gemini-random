# Review Log — P04 0/1 Knapsack 4-Solver Scaling Lab

## Independent Adversarial Reviews
- **R1 (Algorithm Correctness)**:
  - [P0] `branch_and_bound_knapsack` used floating-point `upper_bound` arithmetic, silently pruning optimal branches on integer values `> 2^53` and raising `OverflowError` on `10^400`.
  - [P1] Recursive `memo_dp_knapsack` hit Python's `RecursionError` at `n >= 1000`.
- **R2 (Benchmark Methodology)**:
  - [P1] Legend lacked explicit `<=20 on corr` truncation note for Branch-and-Bound; `repeats=2` and correctness only checked on `instances[0]`.
- **R3 (Visualization & Data Integrity)**:
  - [Verified] 0 CSV-to-JSON discrepancies and 0 quartile ordering violations.
  - [P1] Missing in-panel annotation explaining why Branch-and-Bound stops at `n=20` on `strongly_corr`.

## V2 Remediation & Verification
- Rewrote Branch-and-Bound upper-bound check using exact integer rational arithmetic (`(rem_cap * v_i) // w_i` and exact integer ratio sorting via `cmp_to_key`), verified on `> 2^60` and `10^400` regression tests.
- Rewrote `memo_dp_knapsack` as an explicit iterative stack solver, passing `n = 1200` without `RecursionError`.
- Added `(<=20 on corr)` to the legend and an explicit in-panel callout annotation on `strongly_corr`; upgraded to `repeats=5` with all-5-instance optimal-value verification and visually verified `assets/benchmark.png` via `view_file` (58 CSV rows).
