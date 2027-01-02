# Minimum Spanning Tree (MST) 4-Algorithm Scaling Lab

- **Batch / Slot**: `20270101-g49a` / `P01`
- **Category**: `F` | **Exploration**: `True` | **Real Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Pure-Python empirical scaling lab comparing Kruskal (DSU), Prim (Binary Heap), Prim (Dense O(V^2)), and Boruvka across sparse (E=3V), medium-dense (p=0.35), and near-complete (p=0.80) undirected weighted graphs with 5-instance, 5-repeat IQR curves.

## Reference Projects & Gap Analysis
- [NetworkX minimum_spanning_tree](https://github.com/networkx/networkx) — **Gap**: General graph library that exposes Kruskal/Prim/Boruvka individually without a controlled multi-density pure-Python scaling harness and paired IQR crossover telemetry.
- [SciPy csgraph.minimum_spanning_tree](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.csgraph.minimum_spanning_tree.html) — **Gap**: Compiled Cython Kruskal-only implementation without dense Prim O(V^2) vs. heap Prim vs. Boruvka empirical crossover curves.
- [Boost Graph Library (BGL)](https://www.boost.org/doc/libs/release/libs/graph/doc/table_of_contents.html) — **Gap**: C++ template library focused on compiled throughput rather than zero-dependency reproducible Python scaling experiments with exact integer-weight precision checks.

## V2 Verified Highlights & Remediation
- Sparse (n=320, E=3V): Kruskal (0.6211 ms [0.6160, 0.6522]) and Prim Heap (0.7231 ms [0.7213, 0.7497]) beat Boruvka (3.6407 ms) and Prim Dense (11.5075 ms) by up to 18.5x.
- Medium-dense (n=320, p=0.35): Prim Dense (23.0548 ms) overtakes Kruskal (25.5344 ms), Prim Heap (40.0349 ms), and Boruvka (76.5440 ms).
- Near-complete (n=320, p=0.80): Prim Dense (36.4023 ms [36.3659, 36.5617]) beats Kruskal (59.9308 ms, 1.65x), Prim Heap (134.9746 ms, 3.71x), and Boruvka (157.5387 ms, 4.33x).
- R1/R2/R3 V2 fixes: switched total weight accumulator from float 0.0 to exact integer/numeric sum preserving >10^20 int precision, materialized generator inputs once, increased repeats to 5 across all 5 instances with full cross-algorithm equality checks, and added distinct linestyles to eliminate curve occlusion.

## Benchmark Visualization
![Benchmark Scaling](assets/benchmark.png)

## Quick Start
```bash
python3 -m unittest discover -s tests -v
python3 src/benchmark.py
```

## Review & Verification
- **Adversarial Review**: R1 (Algorithm Correctness), R2 (Benchmark Methodology), R3 (Visualization & Data Integrity) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
