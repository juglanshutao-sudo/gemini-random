# Exact String Matching Benchmark: Naive vs KMP vs Boyer-Moore-Horspool vs Rabin-Karp

**Batch**: `20261231-g26f` | **Slot**: `P04` | **Domain**: `G` | **Category**: `exploration` | **Status**: `V3`

## Overview
Cross-alphabet and adversarial benchmark comparing Naive brute-force, KMP, Boyer-Moore-Horspool, and Rabin-Karp across English, DNA, binary, naive-worst-case, and BMH-worst-case workloads.

## Quick Start & Verification
```bash
python3 -m src.benchmark
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R1 (Fairness & Methodology), R2 (Math & Correctness), R3 (Visual & Statistical)

- Added true BMH O(nm) worst-case workload ('a'*n vs 'b'+'a'*(m-1)), exposing BMH's 37.77 ms / 31.95 cmp/char degeneration vs KMP's 1.14 ms.
- Replaced misleading character-comparison-only Panel A (which hid Rabin-Karp's rolling-hash cost and fabricated a 1e-4 zero bar) with end-to-end wall-clock median runtime +/- IQR across all 5 regimes.
- Fixed Panel B to compute true median + IQR over 9 repeats (instead of mean) and repositioned legend to avoid covering m=128.

## Verified References
- [Knuth, Morris & Pratt (1977) — Fast Pattern Matching in Strings (SIAM J. Comput.)](https://epubs.siam.org/doi/10.1137/0206024)
- [Horspool (1980) — Practical fast searching in strings](https://www.semanticscholar.org/paper/Practical-fast-searching-in-strings-Horspool/d9863889cbb044af4dc2d6975f90e371faf8be7a)
- [Karp & Rabin (1987) — Efficient randomized pattern-matching algorithms](https://doi.org/10.1147/rd.312.0249)
- [Wikipedia — String-searching algorithm](https://en.wikipedia.org/wiki/String-searching_algorithm)
