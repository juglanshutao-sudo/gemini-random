# Range Minimum Query (RMQ) Benchmark: Sparse Table vs Segment Tree vs Sqrt Decomposition vs Linear Scan

- **Batch / Slot**: `20261231-g33w` / `P04`
- **Category**: `F` (Exploration R&D)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Build-overhead, query-latency, and mixed-update benchmark comparing Sparse Table, iterative Segment Tree, Sqrt Decomposition, and Linear Scan across N=512..8192.

## Verified Results & Verification Notes

V2 N=4096, Q=2000 (8 seeds): `SparseTable` wins static uniform queries (`0.432 ms` query, `2.332 ms` total) but explodes to `195.17 ms` on `Mixed_5pct_Update`, where `SegmentTree` dominates (`2.782 ms` total); `LinearScan` (`0.925 ms`) beats all structures on `Static_ShortSpan` due to C-level `min(slice)` and zero build cost.

## Benchmark Visualization (V2)

![Benchmark](assets/benchmark.png)

## Reference Projects & Gap Analysis

- [panyan7/algorithm](https://github.com/panyan7/algorithm) — Competitive programming templates without multi-seed latency benchmarking, build-vs-query breakdown, or input validation.
- [kamyu104/LeetCode-Solutions](https://github.com/kamyu104/LeetCode-Solutions) — Problem-specific implementations lacking controlled static-short-span vs mixed-update workload trade-off analysis.
- [cp-algorithms.com](https://cp-algorithms.com/) — Authoritative algorithmic reference without executable Python multi-seed scaling benchmarks or arbitrary-precision sentinel regression tests.

## V2 Adversarial Review Remediations

Reviewed by: R1 (Methodology & Benchmark Fairness), R2 (Mathematical & Numerical Correctness), R3 (Visual & Statistical Verification).

- R1: Populated previously empty `build_ms` schema field, replicated scaling across 8 seeds with warmup + correctness assertions, and explicitly annotated `SparseTable`'s `O(N log N)` full rebuild penalty on `Mixed_5pct_Update`.
- R2: Eliminated hardcoded `10**18` sentinel in `SegmentTreeRMQ.query` (now uses `ans = None`, verified on `10**20` integers), and added uniform `_validate_range` / `_validate_index` & empty-array guards across all 4 structures.
- R3: Added `iqr_build_ms` and `iqr_query_ms` error bars to Panels B & D, labeled y-ticks below `10^0` (`0.2, 0.5 ms`) in Panel B, added `Full O(N log N) rebuild (193 ms)` callout arrow, and added IQR bands + empirical slopes (`m=1.12, 0.33, 0.15, 0.01`) to Panel C.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
