# Strongly Connected Components (SCC) 4-Algorithm Empirical Scaling Lab

- **Batch**: `20270101-g50a` | **Slot**: `P01` | **Category**: `F` | **Track**: `exploration` | **Stage**: `V3`

## Overview

Empirical scaling laboratory comparing iterative Tarjan, 2-pass Kosaraju, path-based Gabow, and Naive BFS SCC extraction across sparse digraphs, multi-ring condensation DAGs, and layered 3-cycle DAGs.

## Reference Projects & Gap Analysis

- [NetworkX strongly_connected_components](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.components.strongly_connected_components.html): Uses iterative Tarjan; lacks side-by-side multi-regime comparison against Kosaraju, Gabow, and naive quadratic baselines.
- [igraph clusters(mode='strong')](https://python.igraph.org/en/stable/api/igraph.GraphBase.html): C-backed Tarjan implementation; does not expose pure-Python algorithmic constant-factor profiling or condensation-DAG regime sweeps.
- [Boost Graph Library strong_components](https://www.boost.org/doc/libs/release/libs/graph/doc/strong_components.html): Reference C++ Tarjan implementation; our lab adds reproducible median/IQR CSV+JSON benchmarks and a 3-regime publication-grade scaling chart.

## Benchmark Visualization (V2 Verified)

![Benchmark Scaling Chart](assets/benchmark.png)

## Key Verification & Empirical Findings (V2 -> V3)

Across 5 instances x 5 repeats (54 CSV rows): on `layered_small_sccs` (`V=500`, 167 SCCs), `naive_bfs` degrades quadratically to **4.1870 ms** vs `gabow` **0.6417 ms** (**6.5x** speedup), `tarjan` **0.6796 ms** (**6.2x**), and `kosaraju` **0.7123 ms** (**5.9x**). At `V=2000` (667 SCCs), single-pass `gabow` (**2.7317 ms**) and `tarjan` (**2.8599 ms**) consistently outperform two-pass `kosaraju` (**3.1013 ms**) because they avoid materializing the transposed adjacency list.

## Independent Adversarial Review & V2 Remediation Summary

- R1 (Algorithm Correctness): Flagged `bool` endpoints passing `isinstance(u, int)` check (P2). Fixed in V2 by rejecting `bool` explicitly in graph edge validation.
- R2 (Benchmark Methodology): Flagged V1 `dense_p25` collapsing into 1 giant SCC where `naive_bfs` beat linear algorithms (P0). Replaced in V2 with `layered_small_sccs` (3-cycle layers forming V/3 SCCs) to cleanly expose O(V(V+E)) vs O(V+E) scaling.
- R3 (Visualization & Data Integrity): Verified 0 CSV/JSON numeric mismatches and 0 IQR violations; flagged Panel 3 `320`/`450` x-tick collision with minor ticks (P0). Fixed in V2 with uniform `100, 250, 500, 1000, 2000` ticks and `NullFormatter` on minor ticks; re-verified visually via `view_file`.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v && python3 -m src.benchmark
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
