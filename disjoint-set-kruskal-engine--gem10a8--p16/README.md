# Disjoint-Set Union (Path Halving + Rollback DSU) & Kruskal MST Engine (`P16`)

- **Project ID**: `disjoint-set-kruskal-engine--gem10a8--p16`
- **Batch**: `20261230-gem-10a8` | **Category**: `G` | **Status**: `已完成 (V3)`
- **Entrypoint**: `union_find_engine.py`
- **Independent Reviews**: `1`
## Overview
Zero-dependency Python library implementing UnionFind (path halving + union by rank), persistent RollbackDSU (snapshot/rollback without path compression), and Kruskal MST fuzz-verified against Prim across 100 random graphs.

## V2 Independent Review -> V3 Fixes
Added strict node-index bounds checking (rejecting negative/out-of-range indices), RollbackDSU n<0 and snapshot validation, and expanded self-test (n=0/1, negative weights, nested rollbacks; 20k-node/100k-edge MST in ~80 ms).

## Authoritative References
- [Tarjan (1975) Efficiency of a Good But Not Linear Set Union Algorithm, JACM](https://doi.org/10.1145/321879.321884)
- [Kruskal (1956) On the Shortest Spanning Subtree of a Graph, Proc. AMS](https://doi.org/10.1090/S0002-9939-1956-0078686-7)
- [CP-Algorithms — Disjoint Set Union & Rollback DSU](https://cp-algorithms.com/data_structures/disjoint_set_union.html)
