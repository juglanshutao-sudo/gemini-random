# Longest Common Subsequence (LCS) 5-Algorithm Scaling Lab

- **Batch / Slot**: `20270101-g47a` / `P01`
- **Category**: `F` | **Exploration R&D**: `True` | **Real-Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R1 (c_c6beaa45f42c3826 Algorithm), R2 (c_5a3c5c115a5d329c Benchmark), R3 (c_95b0aaa5a461aff8 Visualization)

## Overview
Pure-Python empirical scaling lab comparing 5 LCS paradigms across length-only and full-reconstruction tracks (2D DP, 2-Row DP, Hirschberg divide-and-conquer, Hunt-Szymanski sparse match-list, and Myers/Allison-Dix Bit-Parallel) over DNA (|Sigma|=4), Sparse (|Sigma|=64), and exact 95% similarity regimes.

## Verified V2/V3 Highlights
- DNA alphabet (|Sigma|=4, n=320): Bit-Parallel (len) reaches 0.0677 ms (97.4x faster than 2-Row DP len 6.5919 ms); on full reconstruction, Hunt-Szymanski (5.2579 ms) edges out 2D DP (7.0117 ms) and Hirschberg (14.2918 ms).
- Sparse alphabet (|Sigma|=64, n=320): Hunt-Szymanski (full) drops to 0.3803 ms (18.0x faster than 2D DP 6.8548 ms and 36.4x faster than Hirschberg 13.8525 ms), while Bit-Parallel (len) stays constant at 0.0704 ms.
- Exact 95% similarity (|Sigma|=4, n=320): Bit-Parallel (len) 0.0691 ms, Hunt-Szymanski (full) 5.1473 ms, 2D DP (full) 6.7658 ms.

## Benchmark Visualization
![Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis
- **[GNU diffutils (Myers O(ND) diff)](https://www.gnu.org/software/diffutils/)** — Gap: Production C diff engine focused on line-level edit scripts; lacks side-by-side algorithmic scaling benchmarks across Hirschberg, Hunt-Szymanski, and bit-parallel LCS tracks.
- **[RapidFuzz (C++ bit-parallel LCS)](https://github.com/rapidfuzz/RapidFuzz)** — Gap: Highly optimized SIMD/bit-parallel library without comparative empirical curves showing the exact alphabet-sparsity crossover against Hunt-Szymanski and classic DP.
- **[Python difflib (SequenceMatcher)](https://docs.python.org/3/library/difflib.html)** — Gap: Uses Ratcliff/Obershelp heuristic rather than exact optimal LCS; does not expose Hirschberg linear-space reconstruction or Myers bit-parallel scoring.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
