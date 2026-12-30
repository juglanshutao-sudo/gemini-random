# 二维范围查询：空间哈希网格 vs 四叉树 vs KD-Tree 12 种子实验室

- **项目 ID**：`kd-quadtree-vs-spatial-hash-grid-2d-lab--gem24e1--p15`
- **批次**：`20261230-gem-24e1`（槽位 `P15`）
- **类别**：E · 探索研发与算法实证实验
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3） · 独立评审数：3

## 项目概述

在 12 种子均匀分布与 3 热点偏斜分布（N=1500, r=2.5）上对比 Brute-Force、Uniform Spatial Hash Grid、Point Quadtree 与 2D KD-Tree（全量结果精确等价）。均匀场景下空间哈希较暴力提速 19.44× 且快于 Quadtree 与 KD-Tree（H1 成立）；偏斜热点下当查询半径覆盖热点核时，树遍历开销导致 Quadtree（8.794 ms）与 KD-Tree（3.696 ms）仍慢于扁平空间哈希（2.899 ms）（H2 未成立）；官方结论：部分成立。

## 官方研究结论

- **结论标签**：`部分成立`（经 3 名独立评审审计，12 种子确定性复现）
- **图表与数据**：参见同目录 `results.json` 与 `benchmark_plot.png`

## V0—V3 迭代摘要

- **V0**：完成与历史 368 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成实现与自动化自测/实验验证。
- **V2**：接受 3 名独立只读评审审计。
- **V3**：补全 2D KD-Tree 基线实现并纳入四方精确等价自测与基准对比；增加 Quadtree 越界点校验、记录建树耗时与候选检查数标准差，并优化双子图图例位置。

## 权威参考资料

- [J. L. Bentley (1975) — Multidimensional Binary Search Trees (KD-Tree, CACM)](https://dl.acm.org/doi/10.1145/361002.361007)
- [R. A. Finkel & J. L. Bentley (1974) — Quad Trees: A Data Structure for Retrieval on Composite Keys](https://link.springer.com/article/10.1007/BF00288933)
- [M. Teschner et al. (2003) — Optimized Spatial Hashing for Collision Detection](https://matthias-research.github.io/pages/publications/tetraederCollision.pdf)
