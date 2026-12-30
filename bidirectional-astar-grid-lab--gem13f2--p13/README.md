# Exploratory Lab: Grid Pathfinding Efficiency (Dijkstra vs A* vs Bidirectional A* vs Weighted A*)

- **Project ID**: `bidirectional-astar-grid-lab--gem13f2--p13`
- **Batch**: `20261230-gem-13f2` (`P13`)
- **Category**: `E` — 探索研发与对照实验
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `3`

## Overview

12-seed 64×64 8-connected grid pathfinding benchmark across random-obstacle and 4-room corridor maps. A* cuts expansions by 59.0% vs Dijkstra with 0% suboptimality, while Bidirectional A* cuts only 12.71% on random grids (<25% H1 fail) and expands +55.9% more on rooms; Weighted A* (w=1.5 with node re-opening) cuts room expansions by 60.26% at 2.1018% mean suboptimality (H2 passed). Official verdict: 部分成立.

## Official Exploratory Verdict

- **Official Verdict**: `部分成立` (unanimous across 3 independent reviewers)
- **Artifacts**: `results.json`, `benchmark_plot.png` (12 seeds, V3 verified)

![Benchmark Plot](benchmark_plot.png)

## How to Run

```bash
python3 grid_search_lab.py --self-test
```

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `grid_search_lab.py` and passed initial syntax/unit tests.
- **V2**: Audited by 3 independent read-only subagent reviewer(s).
- **V3**: Enabled node re-opening in Weighted A* (w>1) for strict theoretical w-suboptimality guarantee and logged max_suboptimality_pct (3.79%) plus per-seed bidir_win_rate_pct (83.3% random, 0.0% rooms).

## References

- [Hart, P. E., Nilsson, N. J. & Raphael, B. (1968) A Formal Basis for the Heuristic Determination of Minimum Cost Paths — IEEE TSSC](https://doi.org/10.1109/TSSC.1968.300136)
- [Pohl, I. (1970) Heuristic Search Viewed as Path Finding in a Graph (Weighted A*) — Artificial Intelligence](https://doi.org/10.1016/0004-3702(70)90007-X)
- [Goldberg, A. V. & Harrelson, C. (2005) Computing the Shortest Path: A* Search Meets Graph Theory (Consistent Bidirectional Potential) — SODA](https://dl.acm.org/doi/10.5555/1070432.1070455)
