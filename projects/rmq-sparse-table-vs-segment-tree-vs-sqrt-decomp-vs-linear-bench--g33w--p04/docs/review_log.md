# Independent Adversarial Review & V2 Remediation Log

- **Project**: `rmq-sparse-table-vs-segment-tree-vs-sqrt-decomp-vs-linear-bench--g33w--p04`
- **Batch / Slot**: `20261231-g33w` / `P04`
- **Review Date**: `2026-12-31`
- **Independent Reviewers**: R1 (Methodology & Benchmark Fairness), R2 (Mathematical & Numerical Correctness), R3 (Visual & Statistical Verification)

## V1 -> V2 Remediation Summary

- R1: Populated previously empty `build_ms` schema field, replicated scaling across 8 seeds with warmup + correctness assertions, and explicitly annotated `SparseTable`'s `O(N log N)` full rebuild penalty on `Mixed_5pct_Update`.
- R2: Eliminated hardcoded `10**18` sentinel in `SegmentTreeRMQ.query` (now uses `ans = None`, verified on `10**20` integers), and added uniform `_validate_range` / `_validate_index` & empty-array guards across all 4 structures.
- R3: Added `iqr_build_ms` and `iqr_query_ms` error bars to Panels B & D, labeled y-ticks below `10^0` (`0.2, 0.5 ms`) in Panel B, added `Full O(N log N) rebuild (193 ms)` callout arrow, and added IQR bands + empirical slopes (`m=1.12, 0.33, 0.15, 0.01`) to Panel C.

## Verification Evidence

- Automated unit tests (`python3 -m unittest discover -s tests -v`): **PASS**
- Visual inspection of V1 & V2 `assets/benchmark.png` via image viewer: **PASS**
- Environment note: Remote GitHub push pending due to absent PAT in sandbox (`completed_local_pending_remote_push`).
