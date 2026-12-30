# Splay Tree 自调整伸展树引擎（Zipf 工作集局部性与 Split/Join）

- **项目 ID**：`splay-tree-self-adjusting-engine--gem18e5--p16`
- **所属批次**：`20261230-gem-18e5`（槽位 `P16`）
- **类别**：`G` — 核心数据结构与算法引擎
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`

## 项目简介

纯 Python 零依赖 Sleator-Tarjan 自底向上 Splay Tree 引擎，完整实现 Zig/Zig-Zig/Zig-Zag 伸展、增删查、O(log N) Split/Join、剪枝区间查询、BST/父指针不变式校验及 Zipf 热点访问深度基准。

## 使用与验证

运行 `python3 splay_tree.py --self-test` 执行随机增删查、Split/Join、区间查询与 Zipf 热点局部性自测。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2（MINOR）：V1 缺少 Splay Tree 标志性的 split()/join() 操作与父指针/BST 不变式校验函数，且 range_query 对全树做 O(N) 中序遍历未做区间剪枝。
- **V3**：补齐 split()、join()、verify_invariants() 并将 range_query() 升级为基于边界剪枝的区间遍历；--self-test 全面通过（remaining_size=400, rotations=9850, mean_hot_depth=3.137, split_join_verified=true）。

## 权威参照（≥3）

- [Sleator & Tarjan (1985) — Self-Adjusting Binary Search Trees (JACM)](https://dl.acm.org/doi/10.1145/3828.3835)
- [MIT 6.851 Advanced Data Structures — Splay Trees & Working-Set Theorem](https://courses.csail.mit.edu/6.851/)
- [CP-Algorithms / Open Data Structures — Binary Search Trees](https://opendatastructures.org/)
