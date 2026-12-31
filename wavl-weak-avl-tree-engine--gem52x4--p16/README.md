# Weak AVL (WAVL) 弱平衡二叉搜索树引擎

- **项目 ID**：`wavl-weak-avl-tree-engine--gem52x4--p16`
- **所属批次**：`20261231-gem-52x4`（槽位 `P16`）
- **类别**：E · 算法数据结构与高可靠引擎
- **入口文件**：`wavl_tree.py`
- **独立评审份数**：1（状态：已完成 V3）
## 项目概述

完整实现 Haeupler, Sen & Tarjan (2015) Weak AVL 树，严格维护边秩差 {1,2} 与无 (2,2) 叶节点不变量，包含插入提升/旋转与删除双降级/旋转再平衡；通过 3,000 步随机差分模糊测试及独立评审追加的 5,000 步全步不变量压力测试，2,000 顺序插入耗时 2.34 ms、树高 11。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 1 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：独立评审执行 5,000 步逐操作不变量模糊测试与升序/降序全删压力测试全部零缺陷通过（[PASS]）。

## 权威参照

- [Haeupler, Sen & Tarjan (2015) — Rank-Balanced Trees, ACM Transactions on Algorithms 11(4):30](https://doi.org/10.1145/2689412)
- [Wikipedia — WAVL tree](https://en.wikipedia.org/wiki/WAVL_tree)
- [Adelson-Velsky & Landis (1962) — An algorithm for the organization of information, Soviet Math. Dokl.](https://en.wikipedia.org/wiki/AVL_tree)
