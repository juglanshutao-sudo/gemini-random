# Graph Steiner Tree Benchmark: Exact Dreyfus-Wagner vs KMB vs Mehlhorn vs Takahashi-Matsuyama

**Batch**: `20261231-g26f` | **Slot**: `P03` | **Domain**: `G` | **Category**: `exploration` | **Status**: `V3`

## Overview
Empirical approximation-ratio and runtime scaling benchmark comparing exact Dreyfus-Wagner DP against Kou-Markowsky-Berman, Mehlhorn Voronoi fast approximation, and Takahashi-Matsuyama greedy growth.

## Quick Start & Verification
```bash
python3 -m src.benchmark
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R1 (Fairness & Methodology), R2 (Math & Correctness), R3 (Visual & Statistical)

- Added non-Euclidean Erdos-Renyi random weighted graph family alongside Random Geometric Graphs and increased trials from 15 to 25.
- Eliminated KMB-under-Mehlhorn curve occlusion in Panel A using distinct dashed/offset styling plus p95 tail markers (triangle/inverted-triangle).
- Added runtime IQR error bars and explicit sample size annotations across Panel A and Panel B.

## Verified References
- [Dreyfus & Wagner (1971) — The Steiner problem in graphs (PDF)](https://web.vu.lt/mif/s.jukna/tropical/Dreyfus-Wagner.pdf)
- [Kou, Markowsky & Berman (1981) — A Fast Algorithm for Steiner Trees](https://scholarsmine.mst.edu/comsci_facwork/320/)
- [Mehlhorn (1988) — A faster approximation algorithm for the Steiner problem in graphs (MPI-INF PDF)](https://people.mpi-inf.mpg.de/~mehlhorn/ftp/SteinerTrees.pdf)
- [Wikipedia — Steiner tree problem](https://en.wikipedia.org/wiki/Steiner_tree_problem)
