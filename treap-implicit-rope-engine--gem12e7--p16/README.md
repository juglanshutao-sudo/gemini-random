# P16 · Randomized Treap & Implicit Rope Engine (Lazy Range-Reverse + Range-Sum)

- **Project ID**: `treap-implicit-rope-engine--gem12e7--p16`
- **Batch**: `20261230-gem-12e7` | **Category**: `G (数据结构与核心引擎)` | **Status**: `已完成 (V3)`
- **Entrypoint**: `treap_engine.py` | **Independent Reviews**: `1`

## Overview
Zero-dependency Python randomized binary search tree (Keyed Treap) and Implicit Treap Rope supporting O(log n) split/merge, positional insert/delete, O(log n) lazy range-reversal, range-sum queries, strict index bounds checking, and 800-op differential fuzz verification.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 176 prior projects; registered on `lab/coordination`.
- **V1**: Implemented `treap_engine.py` and passed automated self-tests / baseline verification.
- **V2**: Completed 1 independent read-only subagent review(s).
- **V3**: Added strict bounds validation on insert_at (0 <= idx <= n), delete_at (0 <= idx < n), and range_reverse/range_sum (0 <= lo <= hi <= n), eliminating silent index-0 corruption on negative indices and adding explicit IndexError tests.

## Authoritative References
- [Seidel & Aragon (1996) Randomized Search Trees — Algorithmica](https://doi.org/10.1007/BF01940876)
- [CP-Algorithms — Treap (Cartesian Tree) & Implicit Treap](https://cp-algorithms.com/data_structures/treap.html)
- [Boehm, Atkinson & Plass (1995) Ropes: An Alternative to Strings — Software: Practice and Experience](https://doi.org/10.1002/spe.4380251203)
