# WAVL Tree (弱 AVL 树, Haeupler–Sen–Tarjan 2015) 平衡二叉搜索树引擎

- **项目编号**：`wavl-tree-balanced-bst-engine--gem75x9--p16`（Batch `20270101-gem-75x9` / `P16`）
- **类别**：E · 高性能数据结构与算法工程引擎
- **入口文件**：`wavl_tree.py`
- **独立评审**：1 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

完整实现 Haeupler–Sen–Tarjan (2015) 弱 AVL（Weak AVL）排名平衡二叉搜索树，严格维护无 (0,·)/(·,0) 边、所有节点秩差 ∈{1,2}、叶节点秩为 0 且纯插入后严格退化为 AVL 树等不变式，通过 3,000 步随机插入/删除/查询模糊测试（final_len=240）与 4,000 插入（3.27 ms）/ 2,000 删除（1.02 ms）基准。

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 PASS：核验全部 8 种插入/删除再平衡情形（含双旋与降秩）、3,000 步模糊测试与纯插入严格 AVL 等价性均 100% 通过。
- **V3**：保持完整实现与内置不变式校验器同步，复核模糊测试与性能基准稳定通过。

## 权威参考资料

- [Haeupler, B., Sen, S. & Tarjan, R. E. (2015) — Rank-Balanced Trees, ACM Trans. Algorithms 11(4)](https://doi.org/10.1145/2689412)
- [Wikipedia — WAVL Tree](https://en.wikipedia.org/wiki/WAVL_tree)
- [Tarjan, R. E. — Data Structures and Network Algorithms, SIAM](https://epubs.siam.org/doi/book/10.1137/1.9781611970265)
