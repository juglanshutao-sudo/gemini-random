# Review & Remediation Log — P03 (graph-sp-dijkstra-vs-bellmanford-vs-spfa-vs-astar-bench--g12r--p03)

- **Batch**: `20261230-g12r`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Fixed BLOCKER linear SPFA trap by implementing a true Omega(k^2) gadget+tail FIFO killer graph with quadratic-growth assertion in unit tests.
- Fixed BLOCKER weak A* heuristic by using admissible Manhattan distance on [1.0, 1.35]-weighted grid corridors and added negative-weight DAG tests + -1e-12 SPFA float tolerance.
- Fixed BLOCKER Panel 3 minor x-tick collision with NullFormatter and added '(no coords -> A* N/A)' annotation; visually verified V2 sp_benchmark.png via view_file.

## Post-Remediation Verification

8 seeds: on 2D Grid N=2500 corridor, Manhattan A* runs in 0.29ms (884 relaxations) vs Dijkstra 1.35ms (7,674 relaxations — 8.68x fewer relaxations, 4.66x faster); on Adversarial SPFA Trap N=640 (k=320), SPFA blows up to 19.44ms (102,719 relaxations) vs Dijkstra 0.43ms (958 relaxations — 107.2x more relaxations, 45.2x slower).
