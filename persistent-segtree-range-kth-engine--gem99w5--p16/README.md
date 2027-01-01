# Persistent Segment Tree (主席树) 静态区间第 k 小与版本快照引擎

- **项目 ID**：`persistent-segtree-range-kth-engine--gem99w5--p16`
- **批次 / 槽位**：`20270102-gem-99w5` / `P16`
- **类别**：E（算法与数据结构核心引擎）
- **入口文件**：`persistent_segtree.py`
- **配额属性**：探索研发=否 · 真实需求证据=否 · 独立评审=1 人次
- **当前状态**：`已完成 (V3)`

## 简介

纯 Python 不可变路径复制持久化权值线段树（主席树）引擎，支持 O(log n) 版本差分构建、区间第 k 小查询与区间值域计数，经 2,000 步随机差分模糊测试零误差通过。

## V3 评审修复与验证记录

独立评审 Reviewer-A 判定 PASS；`persistent_segtree.py --self-test` 复验通过（fuzz=2000 steps, build_2k_ms=8.19, query_5k_ms=7.43, checksum=54780）。

## 真实权威参照

- [Driscoll, Sarnak, Sleator & Tarjan (1989): Making Data Structures Persistent (JCSS)](https://doi.org/10.1016/0022-0000(89)90034-2)
- [CP-Algorithms: Segment Tree — Preserving the History of its Values (Persistent Segment Tree)](https://cp-algorithms.com/data_structures/segment_tree.html#preserving-the-history-of-its-values-persistent-segment-tree)
- [Okasaki (1998): Purely Functional Data Structures (Cambridge University Press)](https://doi.org/10.1017/CBO9780511530104)
