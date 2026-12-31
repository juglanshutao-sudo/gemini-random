# Splay Tree vs AVL / Randomized Treap / Plain BST 局部性访问探索评测

- **项目编号**：`splay-vs-avl-treap-bst-access-lab--gem80c5--p12`（批次 `20270101-gem-80c5` / 槽位 `P12`）
- **类别**：Category D | **探索项目**：是 | **真实需求证据**：否 | **独立评审数**：3
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`

## 项目简介
12 种子可复现二叉搜索树局部性对照实验，官方结论「有条件成立」：Zipf 偏态下 Splay 4.681 次/查显著优于 AVL 9.234（t=-21.27）；动态工作集下 Splay 5.846 显著优于 AVL 9.209（t=-146.53）；而在零局部性均匀随机下 Splay 12.590 显著劣于 AVL 9.229（t=317.76），精确印证工作集边界。

## 可证伪假设与失败判据
- **研究假设**：假设 H1–H3（动态最优性与工作集定理实证）：在 N=1,024 键规模、12 种子统一对称节点访问计数下，Splay 树在 Zipf α=1.5 偏态访问与动态工作集（30 热键/500 查询）上显著优于严格平衡的 AVL 树，但在无局部性的均匀随机访问上显著劣于 AVL 树。
- **失败判据**：若 Splay 在 Zipf 或工作集负载下无法显著击败 AVL（df=11, t_crit=2.201），或在均匀随机访问下仍优于 AVL，则假设条件边界不成立。
- **官方结论**：**有条件成立**

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与复验记录
- **V0**：完成立项登记、需求/文献对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并完成首轮自动化测试与基准运行。
- **V2**：组织独立子智能体评审（共 3 名评审员）。
- **V3**：三名独立评审（Reviewer-A/B/C）指出 SplayTree._splay 与 AVL/Treap/BST 的比较计数口径不一致 → V3 已统一为对称节点访问计数并重跑确认「有条件成立」，图表视觉复检无重叠。

## 权威参照（≥ 3 项）
- [Sleator & Tarjan (1985) — Self-Adjusting Binary Search Trees (JACM)](https://www.cs.cmu.edu/~sleator/papers/self-adjusting.pdf)
- [Seidel & Aragon (1996) — Randomized Search Trees (Treaps, Algorithmica)](https://faculty.washington.edu/aragon/pubs/rst96.pdf)
- [Adelson-Velsky & Landis (1962) — AVL Tree Reference (Wikipedia)](https://en.wikipedia.org/wiki/AVL_tree)
