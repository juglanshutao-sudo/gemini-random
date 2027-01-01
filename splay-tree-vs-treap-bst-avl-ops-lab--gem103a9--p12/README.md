# 自调整伸展树（Splay Tree）vs AVL vs Treap vs 朴素 BST 在 Zipf/均匀负载下的 12 种子对照实验

- **项目编号**：`splay-tree-vs-treap-bst-avl-ops-lab--gem103a9--p12`
- **所属批次**：`20270102-gem-103a9`（槽位 `P12`）
- **分类**：D（探索研发与对照实验）
- **入口文件**：`experiment.py`
- **迭代阶段**：V3（已完成）
- **独立评审数**：3
- **官方实验结论**：`有条件成立`

## 项目简介

12 种子探索实验比较 Splay Tree、AVL、Treap 与朴素 BST 在偏斜 Zipf(s=1.35) 与均匀随机访问负载下的平均比较深度：在 Zipf 负载下 Splay（5.50）显著低于 AVL（9.14，t=−36.80）、Treap（11.70，t=−12.21）与 BST（11.55，t=−13.60）；但在均匀负载下 Splay（11.93）显著劣于 AVL（8.88，t=+234.06）与 Treap（11.27，t=+4.27，df=11，t_crit=2.201）。官方结论：有条件成立。

## V3 评审修复与复验

3 名独立评审（Reviewer-A/B/C）全部给出 PASS，核验配对 t 检验零误差复现（max_abs_err=0.000e+00）及图表布局清晰，直接冻结 V3。

## 权威参照（≥3）

- [Sleator, D. D. & Tarjan, R. E. (1985): Self-Adjusting Binary Search Trees (JACM)](https://doi.org/10.1145/3828.3835)
- [Seidel, R. & Aragon, C. R. (1996): Randomized Search Trees (Algorithmica)](https://doi.org/10.1007/BF01940876)
- [Adelson-Velsky, G. & Landis, E. (1962): An algorithm for the organization of information (AVL Trees)](https://en.wikipedia.org/wiki/AVL_tree)
