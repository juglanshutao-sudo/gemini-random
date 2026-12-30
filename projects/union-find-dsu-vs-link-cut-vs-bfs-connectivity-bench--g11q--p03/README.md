# Dynamic Graph Connectivity Lab: Quick-Find vs DSU vs Link-Cut Tree vs Dynamic BFS

- **批次 / 槽位**: `20261230-g11q` / `P03`
- **类别 / 标签**: `G` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

7-seed pure-Python benchmark comparing Quick-Find, Disjoint Set Union (path compression + union by rank), Sleator-Tarjan Link-Cut Trees, and Dynamic BFS across incremental connectivity and fully dynamic spanning-path cut/query/link workloads.

## 核心机制

Fully dynamic spanning-path benchmark (N-vertex path with middle cuts, endpoint queries, and relinks forcing Theta(N) BFS vs O(log N) Link-Cut), lazy reversal _push(x) fix in LinkCutTree.find_root, self-loop safety in DynamicBFS, strict vertex bounds validation across all 4 structures, and median/IQR bands.

## V2–V3 实测结果与验收结论

7 seeds (pure Python, N=2000): Incremental 3N mixed ops DSU 1.99ms (3.12 ops/op) vs LinkCut 45.06ms (31.03 ops/op) vs QuickFind 94.82ms (599.37 ops/op) vs BFS 200.72ms (575.88 ops/op); Dynamic Spanning Path (60 cut/query/link rounds) LinkCut 3.36ms (63.59 ops/op) vs BFS 22.00ms (2266.53 ops/op) — 6.5x faster wall-clock and 35.6x fewer internal ops.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER sparse dynamic workload by introducing bench_dynamic_spanning_path forcing Theta(N) BFS vs O(log N) Link-Cut.
- Fixed LinkCutTree.find_root lazy _push(x) before descending left[x], fixed DynamicBFS self-loop KeyError, and added _check_vertex bounds checks rejecting negative indices.
- Standardized internal op accounting, added warmup + 7 seeds + median/IQR bands + shared top legend, and visually verified V2 connectivity_benchmark.png via view_file.

## 参考项目与文献

- https://collaborate.princeton.edu/en/publications/efficiency-of-a-good-but-not-linear-set-union-algorithm/
- https://collaborate.princeton.edu/en/publications/a-data-structure-for-dynamic-trees/
- https://u.cs.biu.ac.il/~liamr/p723-holm.pdf
- https://cp-algorithms.com/data_structures/disjoint_set_union.html
- https://ocw.mit.edu/courses/6-851-advanced-data-structures-spring-2012/c69a336f8193184287cb335bd5ed25f7_MIT6_851S12_L19.pdf
