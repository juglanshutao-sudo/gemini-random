# Minimum Vertex Cover Solvers Benchmark (2-Approx / Greedy Degree / LP Rounding / Branch-and-Bound)

- **Batch / Slot**: `20261231-g27m` / `P03`
- **Domain**: `G` | **Exploration R&D**: `True` | **Real-Demand Utility**: `False`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/benchmark.py`

## 1. Overview & Core Mechanism
Controlled Minimum Vertex Cover benchmark comparing Maximal-Matching 2-Approx, Greedy Max-Degree, Nemhauser-Trotter LP Rounding, and Exact Branch-and-Bound across ER, BA, and Chvatal GreedyTrap graphs.

**Core Mechanism**: Half-integral bipartite matching Nemhauser-Trotter LP relaxation, Chvatal bipartite GreedyTrap(k=12) adversarial family, and exact kernelized branch-and-bound oracle.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/KarlsruheMIS/KaMIS
- https://github.com/KarlsruheMIS/pace-2019
- https://github.com/networkx/networkx

**Gap Analysis**: KaMIS and PACE-2019 focus on massive C++ exact/heuristic solvers while NetworkX ships only basic 2-approx; neither provides an apples-to-apples Python benchmark contrasting raw LP rounding, greedy degree, and Chvatal adversarial traps against an exact oracle.

## 3. Key Verification Results & Findings
- **ER(n=36, N=20)**: `Greedy` `1.0398×` (p95 `1.0874`, `0.0494 ms`) < `2-Approx` `1.4366×` (`0.0041 ms`) < 纯 `LP-Rounding(NT)` `1.5900×` (`0.0499 ms`)，Exact BnB `1.0×` (`1.0788 ms`)。
- **BA(n=40, N=20)**: `Greedy` `1.0210×` (p95 `1.0520`) < `2-Approx` `1.4470×` < `LP-Rounding` `1.7625×`。
- **对抗反例 `GreedyTrap(k=12)`**: `Greedy` 退化至 **`1.9167×` OPT**，`2-Approx` 为 **`1.8333×`**，而 **`LP-Rounding(NT)` 由 König 定理精确命中 `1.0000×` OPT**。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
