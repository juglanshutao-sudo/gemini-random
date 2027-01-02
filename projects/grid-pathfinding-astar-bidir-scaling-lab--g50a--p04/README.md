# Exact Grid Pathfinding Scaling Lab (A*, Bidirectional A*, Bidirectional BFS & Dijkstra)

- **Batch**: `20270101-g50a` | **Slot**: `P04` | **Category**: `F` | **Track**: `exploration` | **Stage**: `V3`

## Overview

Empirical scaling laboratory comparing exact shortest-path runtime and nodes expanded for A* (Manhattan), Bidirectional A*, Bidirectional BFS, and Standard BFS/Dijkstra across Open Grids, Random 25% Obstacles, and Concave U-Trap Barriers.

## Reference Projects & Gap Analysis

- [Red Blob Games Pathfinding Guide](https://www.redblobgames.com/pathfinding/a-star/introduction.html): Interactive pedagogical reference; our lab adds reproducible multi-topology scaling curves (N=30..140) and quantitative meet-in-the-middle U-trap regressions.
- [Moving AI Lab Benchmarks](https://movingai.com/benchmarks/grids.html): Standard grid pathfinding benchmarks; our lab isolates synthetic open, random-25%, and concave U-trap regimes to expose heuristic tie-breaking and bidirectional failure modes.
- [python-pathfinding](https://github.com/brean/python-pathfinding): General Python pathfinding library; lacks exact side-by-side node-expansion IQR profiling across bidirectional vs unidirectional search.

## Benchmark Visualization (V2 Verified)

![Benchmark Scaling Chart](assets/benchmark.png)

## Key Verification & Empirical Findings (V2 -> V3)

Across 5 instances x 5 repeats (`N=30..140`, 60 CSV rows): with V2 `(f, -g)` tie-breaking, on `open_grid` (`140x140`), `astar` expands only **254** nodes in **0.3958 ms** vs `standard_bfs` **19,506** nodes in **14.5576 ms** (**76.8x** fewer nodes, **36.8x** speedup). On `random_25` (`140x140`), `astar` takes **1.4855 ms** (1,073 nodes) vs `standard_bfs` **10.2867 ms** (14,629 nodes, **6.92x** speedup). On `utrap_maze` (`140x140`), `astar` (**7.7713 ms**, 6,129 nodes) is **1.78x** faster than `standard_bfs` (**13.8302 ms**), whereas `bidir_astar` suffers a severe meet-in-the-middle U-trap penalty (**29.6603 ms**, 15,594 nodes).

## Independent Adversarial Review & V2 Remediation Summary

- R1 (Algorithm Correctness): Flagged missing ragged-grid row-length validation and docstring note on 4-neighbor unit-cost grids (P2). Added strict rectangular grid validation in V2.
- R2 (Benchmark Methodology): Found P0 A* tie-breaking bug `(f, +g)` causing O(N^2) expansions on open grids instead of O(N). Fixed to `(f, -g)` (preferring larger g / smaller h on ties) in V2, cutting open-grid expansions at N=140 from quadratic down to 254 nodes.
- R3 (Visualization & Data Integrity): Verified 0 CSV/JSON mismatches, 0 IQR violations, and crisp 2-row Runtime & Nodes Expanded panels in V2.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v && python3 -m src.benchmark
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
