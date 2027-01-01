# P16 — 顺序统计树堆 (Order-Statistic Treap) 动态秩与第 k 小引擎

- **项目 ID**: `order-statistic-treap-rank-engine--gem87j2--p16`
- **批次**: `20270101-gem-87j2` | **分类**: `E` (经典数据结构与算法引擎) | **状态**: `已完成 (V3)`
- **入口文件**: `ost_treap.py` | **独立评审**: `1 名`

## 概述

纯 Python 零依赖随机化顺序统计树堆（Treap）引擎，基于分裂/合并（split/merge）原语实现期望 O(log n) 插入、删除、第 k 小查询（kth）、严格秩查询（rank_of）与区间计数（range_count），内置 5,000 步随机模糊测试对抗有序列表基准与 4,000 次插入 + 1,000 次第 k 小微基准。

## 验证与 V3 迭代记录

- **实测验证**: python3 ost_treap.py --self-test -> OST-TREAP SELF-TEST PASS: fuzz=5000 steps, final_len=1311, bench_4k_ins_1k_kth_ms=19.04。
- **V3 修复与复验**: 经独立评审运行 --self-test 核验 5,000 步模糊测试、BST/堆/子树大小不变量及性能基准全部通过（Pass）。

## 参考来源

- [Seidel, R. & Aragon, C. R. (1996) — Randomized Search Trees, Algorithmica 16(4-5): 464-497](https://doi.org/10.1007/BF01940876)
- [Cormen, T. H., Leiserson, C. E., Rivest, R. L. & Stein, C. (2022) — Introduction to Algorithms (4th ed.), Chapter 14: Augmenting Data Structures](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [CP-Algorithms — Treap (Cartesian Tree) Implicit & Order-Statistic Implementation](https://cp-algorithms.com/data_structures/treap.html)
