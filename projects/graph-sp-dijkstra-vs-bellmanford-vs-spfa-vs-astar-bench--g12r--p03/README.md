# Single-Source Shortest Paths Lab: Dijkstra vs Manhattan A* vs Bellman-Ford vs SPFA

- **批次 / 槽位**: `20261230-g12r` / `P03`
- **类别 / 标签**: `G` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

8-seed pure-Python shortest-path benchmark contrasting Binary-Heap Dijkstra, admissible Manhattan A*, Bellman-Ford, and FIFO SPFA across 2D weighted grid corridors up to N=2500, negative-weight DAGs, and a true Omega(k^2) SPFA adversarial chain trap.

## 核心机制

Tight admissible Manhattan heuristic on [1.0, 1.35]-weighted 2D grid corridors, verified Omega(k^2) FIFO SPFA killer graph (gadget chain + tail wave triggering >100x relaxations over Dijkstra), float-tolerant negative-cycle detection (-1e-12), and NullFormatter clean log x-ticks.

## V2–V3 实测结果与验收结论

8 seeds: on 2D Grid N=2500 corridor, Manhattan A* runs in 0.29ms (884 relaxations) vs Dijkstra 1.35ms (7,674 relaxations — 8.68x fewer relaxations, 4.66x faster); on Adversarial SPFA Trap N=640 (k=320), SPFA blows up to 19.44ms (102,719 relaxations) vs Dijkstra 0.43ms (958 relaxations — 107.2x more relaxations, 45.2x slower).

## V2 独立对抗评审整改摘要

- Fixed BLOCKER linear SPFA trap by implementing a true Omega(k^2) gadget+tail FIFO killer graph with quadratic-growth assertion in unit tests.
- Fixed BLOCKER weak A* heuristic by using admissible Manhattan distance on [1.0, 1.35]-weighted grid corridors and added negative-weight DAG tests + -1e-12 SPFA float tolerance.
- Fixed BLOCKER Panel 3 minor x-tick collision with NullFormatter and added '(no coords -> A* N/A)' annotation; visually verified V2 sp_benchmark.png via view_file.

## 参考项目与文献

- https://ir.cwi.nl/pub/9256/9256D.pdf
- https://www.cs.yale.edu/homes/lans/readings/routing/bellman-routing-1958.pdf
- https://www.cs.auckland.ac.nz/courses/compsci709s2c/resources/Mike.d/astarNilsson.pdf
- https://cp-algorithms.com/graph/dijkstra.html
- https://cp-algorithms.com/graph/bellman_ford.html
- https://networkx.org/documentation/stable/reference/algorithms/shortest_paths.html
- https://www.boost.org/latest/libs/graph/doc/html/graph/algorithms/shortest_paths/shortest_paths_overview.html
