# Adversarial Review & V2 Remediation Log (P02)

## Reviewers
- **R1 (Algorithm Correctness, subagent `c_c6beaa45f42c3826`)**: Flagged `legendre_symbol` domain validation and unbounded randomized trials in Cantor-Zassenhaus/Cipolla.
- **R2 (Benchmark Methodology, subagent `c_5a3c5c115a5d329c`)**: Caught Miller-Rabin primality checks executing inside timed loops and fixed-seed RNG recreation inside Cantor-Zassenhaus.
- **R3 (Visualization & Data Integrity, subagent `c_95b0aaa5a461aff8`)**: Caught panel-3 X-axis tick collision between `1` and `4`, unshared Y-axes, missing IQR bars, and ASCII `us`/`v2`.

## V2 Remediations Applied & Verified
1. Added strict input validation (`p > 2`, primality check when `validate=True`) and bounded `max_trials` with deterministic per-call RNG handling (`3/3` unit tests PASS).
2. Separated primality validation (`validate=False` in timed kernel loops) and pre-generated 3 independent prime/residue instances per point (49 CSV rows).
3. Switched panel-3 X-axis to `log2` scale with clean ticks `[1, 4, 16, 32, 64, 128, 192]`, shared Y-axes across all 3 panels, added `±IQR/2` error bars and Unicode `μs` / `v₂` labels; visually verified zero tick collision.
