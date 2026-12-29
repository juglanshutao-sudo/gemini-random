# P12 — Exact k-NN Curse of Dimensionality: KD-Tree vs Ball-Tree vs Brute-Force Lab

- **Project ID**: `kd-tree-curse-dim-lab--gem9c4f--p12`
- **Batch**: `20261230-gem-9c4f` | **Category**: `E` | **Status**: `已完成 (V3)`
- **Entrypoint**: `kdtree_lab.py` | **Independent Reviews**: `3`
- **Official Verdict**: `成立`

## Overview
10-seed exact k-NN (k=10, N=3000) pruning benchmark across d in {2, 4, 8, 16, 32} comparing KD-Tree, Ball-Tree, and Brute-Force with apples-to-apples leaf point evaluations, separate node-check counts, and 2000/2000 exactness verification.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: All 3 Independent Reviewers (A, B, C) flagged asymmetric evaluation counting (Ball-Tree included 511 internal/leaf center checks yielding 117.03%, while KD-Tree counted leaf points only) and exact-match checking only 1 of 40 queries per seed.
- **V3 (Fixes & Regression)**: Separated apples-to-apples leaf point_eval_pct from node_checks for both trees and verified 2000/2000 exact k-NN matches across 10 seeds x 5 dims x 40 queries: KD evaluates 1.73% (d=2), 7.86% (d=4), 84.81% (d=8 vs Ball 36.05%), 100.0% (d=16/32; Ball 99.99%/100.0%). Official Verdict: 成立.

## Authoritative References
- [Bentley (1975) Multidimensional Binary Search Trees Used for Associative Searching, CACM](https://dl.acm.org/doi/10.1145/361002.361007)
- [Omohundro (1989) Five Balltree Construction Algorithms, ICSI TR-89-063](https://www.icsi.berkeley.edu/icsi/node/2437)
- [Weber, Schek & Blott (1998) A Quantitative Analysis and Performance Study for Similarity-Search Methods in High-Dimensional Spaces, VLDB](https://www.vldb.org/conf/1998/p194.pdf)

## Benchmark Plot
![Benchmark Plot](benchmark_plot.png)
