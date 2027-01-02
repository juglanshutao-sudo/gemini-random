# Adversarial Review & V2 Remediation Log (P01)

## Reviewers
- **R1 (Algorithm Correctness, subagent `c_c6beaa45f42c3826`)**: Flagged Hirschberg asymmetric-length swap orientation and requested exhaustive tests in both `len(a) < len(b)` and `len(a) > len(b)` directions.
- **R2 (Benchmark Methodology, subagent `c_5a3c5c115a5d329c`)**: Flagged conflation of length-only vs full-reconstruction contracts, plus potential no-op character mutation in `high_sim_95` generator.
- **R3 (Visualization & Data Integrity, subagent `c_95b0aaa5a461aff8`)**: Verified 0 CSV-to-JSON mismatches; flagged missing IQR error bars, panel-3 legend overlap, and ASCII `|Sigma|` axis labels.

## V2 Remediations Applied & Verified
1. Fixed Hirschberg swap to preserve exact subsequence ordering and added `test_asymmetric_lengths_both_directions` (`3/3` unit tests PASS).
2. Split benchmark into explicit `(full)` vs `(len)` tracks (5 algorithms, 75 CSV rows, 3-instance median) and guaranteed non-identity character substitution for exact 95% similarity.
3. Re-rendered `assets/benchmark.png` with shared Y-axes, `±IQR/2` error bars, Unicode `|Σ|`, and non-overlapping legend in panel 3 (`center right`); visually verified via real image inspection.
