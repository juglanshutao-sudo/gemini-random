# Adversarial Review & Remediation Log — P04 (20261231-g26f)

- **Project**: `string-matching-naive-vs-kmp-vs-boyer-moore-horspool-vs-rabin-karp-bench--g26f--p04`
- **Independent Reviewers**: R1 (Fairness & Methodology), R2 (Math & Correctness), R3 (Visual & Statistical)
- **Status**: All P0/P1 findings remediated in V2 and re-verified in V3.

## Remediations Applied (V1 -> V2 -> V3)
- Added true BMH O(nm) worst-case workload ('a'*n vs 'b'+'a'*(m-1)), exposing BMH's 37.77 ms / 31.95 cmp/char degeneration vs KMP's 1.14 ms.
- Replaced misleading character-comparison-only Panel A (which hid Rabin-Karp's rolling-hash cost and fabricated a 1e-4 zero bar) with end-to-end wall-clock median runtime +/- IQR across all 5 regimes.
- Fixed Panel B to compute true median + IQR over 9 repeats (instead of mean) and repositioned legend to avoid covering m=128.

## Verification Evidence
- Unit tests (`python3 -m unittest discover -s tests -v`): **PASSED**
- Benchmark re-executed (`python3 -m src.benchmark`): **PASSED**
- Updated chart (`assets/benchmark.png`) visually re-verified via `view_file`: **PASSED**
