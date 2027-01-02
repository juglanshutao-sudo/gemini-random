# Review Log — P03 Exact String Matching (KMP, BMH, Rabin-Karp, Naive) Scaling Lab

## Independent Adversarial Reviews
- **R1 (Algorithm Correctness)**:
  - [P2] Fixed small base `257` in Rabin-Karp left it vulnerable to deterministic hash-collision inputs.
- **R2 (Benchmark Methodology)**:
  - [P0] `periodic_adv` (`a^(n-1)b` vs `a^(m-1)b`) triggered Naive's worst case but allowed BMH to skip quickly instead of exposing BMH's true `O(nm)` worst case.
  - [P0] `periodic_adv` was deterministic across all 5 seeds.
- **R3 (Visualization & Data Integrity)**:
  - [Verified] 0 CSV-to-JSON discrepancies and 0 quartile ordering violations.
  - [P1] Linear x-axis crowded `2000` and `5000` tick labels.

## V2 Remediation & Verification
- Upgraded Rabin-Karp to randomized base under `2^61 - 1` (Mersenne prime) with exact substring verification on hash match.
- Replaced `periodic_adv` with `bmh_adv` (`pat = z + c^(m-1)` against `c`-dominated text with seed-varied alphabet symbols and planted matches), cleanly exposing BMH's 33.0x slowdown vs. KMP (`116.5873 ms` vs `3.5298 ms` at `n=40000`).
- Switched benchmark to `repeats=5`, all-5-instance match-list equality verification, log-scale x-axis, and distinct linestyles; visually verified `assets/benchmark.png` via `view_file` (60 CSV rows).
