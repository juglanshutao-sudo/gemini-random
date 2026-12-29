# Pathfinder Heuristic Lab (`P13` · Batch `20261230-gem-9b2e`)

- **Category**: `F` | **Status**: `已完成 (V3)` | **Independent Reviews**: `3`
- **Entrypoint**: `pathfinder_lab.py`
- **Exploratory R&D Official Verdict**: `部分支持`

## Overview
Exploratory R&D benchmark comparing Dijkstra, A* (w=1.0), Weighted A* (w=1.5, 2.5), and exact average-potential Bidirectional A* across 3 grid topologies x 5 seeds with 20-grid adversarial optimality fuzzing.

## V2 Independent Review & Fixes
3-Reviewer Verdict: 部分支持 (Unanimous A & C). Bidirectional A* has 0/20 optimality counterexamples and Weighted A* (w=2.5) cuts bug-trap expansions by 95.24% (max ratio 1.1311), but average-potential Bidirectional A* reduces random-obstacle expansions by only 11.95% (<30% target).

## References
- [Ira Pohl (1970) Heuristic Search Viewed as Path Finding in a Graph (Weighted A*)](https://www.sciencedirect.com/science/article/pii/000437027090007X)
- [Goldberg & Harrelson (2005) Computing the Shortest Path: A* Search Meets Graph Theory](https://www.microsoft.com/en-us/research/publication/computing-the-shortest-path-a-search-meets-graph-theory/)
- [Holte et al. (2016) Bidirectional Search That Is Guaranteed to Meet in the Middle (MM)](https://ojs.aaai.org/index.php/AAAI/article/view/10435)
