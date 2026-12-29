# P16 — From-Scratch Augmented AVL Interval Tree & O(n log n) Line-Sweep Engine

- **Project ID**: `interval-tree-sweep-engine--gem9c4f--p16`
- **Batch**: `20261230-gem-9c4f` | **Category**: `G` | **Status**: `已完成 (V3)`
- **Entrypoint**: `interval_engine.py` | **Independent Reviews**: `1`

## Overview
Pure-Python balanced Augmented AVL Interval Tree (O(log n) insert, O(log n + k) closed-interval overlap and stabbing queries) paired with O(n log n) interval merging and peak-concurrency line-sweep.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: Independent Reviewer C flagged that merge_intervals had zero unit test coverage in run_self_tests() and AVLIntervalTree.insert() did not reject NaN endpoints.
- **V3 (Fixes & Regression)**: Added math.isnan guard in insert() and comprehensive unit + 200-trial fuzz coverage for merge_intervals and negative/float max_overlap_depth; 20k-interval height=18, 116.5ms insert, 1.56ms for 500 stab queries (PASS).

## Authoritative References
- [Cormen, Leiserson, Rivest & Stein — CLRS Ch. 14.3 Interval Trees](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [de Berg et al. — Computational Geometry: Algorithms and Applications (Ch. 10 Interval Trees)](https://link.springer.com/book/10.1007/978-3-540-77974-2)
- [Adelson-Velsky & Landis (1962) An Algorithm for the Organization of Information (AVL Trees)](https://en.wikipedia.org/wiki/AVL_tree)
