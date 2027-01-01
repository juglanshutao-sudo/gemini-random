# Exact 1-NN Spatial Index Scaling Lab (KD-Tree, Ball-Tree, Uniform Grid & Curse of Dim)

- **Batch**: `20270101-g50a` | **Slot**: `P03` | **Category**: `F` | **Track**: `exploration` | **Stage**: `V3`

## Overview

Empirical scaling laboratory comparing exact 1-NN query-only and end-to-end (build + 60 queries) latency across KD-Tree, Ball-Tree, 2D Uniform Grid Hash, and Brute-Force linear scan in 2D Uniform, 2D Clustered Islands, and 12D Uniform spaces.

## Reference Projects & Gap Analysis

- [SciPy cKDTree](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.cKDTree.html): Compiled C++ KD-Tree; lacks side-by-side Ball-Tree and 2D Uniform Grid Hash comparisons separating index build time from query latency.
- [scikit-learn NearestNeighbors (kd_tree / ball_tree)](https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.NearestNeighbors.html): Supports KD-Tree and Ball-Tree; our lab explicitly measures pure-Python build vs query crossover and 12D curse-of-dimensionality breakdown.
- [nanoflann](https://github.com/jlblancoc/nanoflann): Header-only C++ KD-Tree; our lab adds 2D uniform spatial hashing and a 2-row Query-Only vs End-to-End visualization.

## Benchmark Visualization (V2 Verified)

![Benchmark Scaling Chart](assets/benchmark.png)

## Key Verification & Empirical Findings (V2 -> V3)

Across 5 instances x 5 repeats (`N=200..5000`, 60 queries, 55 CSV rows): at `N=5000` on `uniform_2d`, `grid2d` dominates both query (**0.4839 ms**, **261.5x** faster than `bruteforce` 126.5597 ms) and end-to-end total (**5.2478 ms**, **24.9x** faster than `bruteforce` 130.7613 ms). `balltree` achieves fast 2D queries (**2.2207 ms**) but pays **50.3819 ms** build overhead (**96.0%** of its 52.4698 ms total). On `clustered_2d`, `kdtree` wins query time (**2.8024 ms** vs `grid2d` 5.9264 ms), while `grid2d` wins one-shot total (**10.024 ms** vs `kdtree` 12.8292 ms). On `uniform_12d`, the Curse of Dimensionality makes `bruteforce` (**259.2256 ms** query / **265.3764 ms** total) beat both `kdtree` (**279.3839 ms** / **295.1516 ms**) and `balltree` (**275.4081 ms** / **423.8914 ms**).

## Independent Adversarial Review & V2 Remediation Summary

- R1 (Algorithm Correctness): Found P0 bug in `UniformGrid2DNN.query` early break on `r > max_ring` returning wrong NN on outside-bbox queries (190/3000 failures) and missing `NaN`/`Inf`/dim-mismatch query validation (P1). Fixed in V2 by computing exact cell-distance lower bound and clamping queries to grid bbox + full input validation; verified 0 mismatches against brute-force.
- R2 (Benchmark Methodology): Flagged omitted index build time masking up to 96% of Ball-Tree's total cost (P0). Added `build_ms`, `total_ms`, `total_p25_ms`, `total_p75_ms` to CSV/JSON and a 2-row Query-Only vs Build+Query chart in V2.
- R3 (Visualization & Data Integrity): Verified 0 numeric mismatches and clean 2-row visual layout with crisp log ticks and non-overlapping legend in V2.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v && python3 -m src.benchmark
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
