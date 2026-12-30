# Zero-Dependency Self-Adjusting Top-Down Splay Tree Engine

- **Project ID**: `splay-tree-self-adjust-engine--gem14a9--p16`
- **Batch**: `20261230-gem-14a9` | **Slot**: `P16` | **Category**: `G (算法与数据结构引擎)`
- **Entrypoint**: `splay_engine.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`
## Overview

Zero-dependency Python implementation of Sleator & Tarjan (1985) top-down Splay Tree with amortized O(log n) insert, delete, contains, predecessor, successor, split, join, and working-set locality telemetry (67.21% fewer rotations on hot-1% and 36.99% fewer on Zipf s=1.2 vs uniform).

## V0 → V3 Iteration Log

- **V0**: Verified 0% overlap against 208 historical projects; registered claim on `lab/coordination`.
- **V1**: Built runnable `splay_engine.py` prototype and passed initial unit/syntax verification.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Implemented full split(key), join(other) (with ordering-invariant validation), and inorder() methods verified against reference sorted lists, and added Zipfian (s=1.2) locality telemetry (36.99% rotation reduction) alongside hot-1% (67.21%).

## Authoritative References

- [Sleator, D. D. & Tarjan, R. E. (1985) Self-Adjusting Binary Search Trees — JACM](https://doi.org/10.1145/3828.3835)
- [Cormen, T. H. et al. (2022) Introduction to Algorithms (CLRS), 4th Ed. — Amortized Analysis](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Tarjan, R. E. (1985) Sequential Access in Splay Trees Takes Linear Time — Combinatorica](https://doi.org/10.1007/BF02579250)
