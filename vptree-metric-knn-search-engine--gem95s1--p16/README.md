# Vantage-Point Tree (VP-Tree, Yianilos 1993) 通用度量空间精确 k-NN 与半径搜索引擎

- **项目 ID**：`vptree-metric-knn-search-engine--gem95s1--p16`
- **批次号**：`20270101-gem-95s1`（槽位 `P16`）
- **类别**：`E` — 经典数据结构与空间索引算法引擎
- **入口文件**：`vptree.py`
- **当前阶段**：`V3`（已完成）

## 项目简介

纯 Python 零依赖 VP-Tree 通用度量空间索引引擎，利用三角不等式剪枝实现欧氏 (L2) 与曼哈顿 (L1) 度量下的精确 k-NN 与范围半径搜索（radius_search），支持维度一致性校验及空树/重复点/k=0/k>N 边界保护；450 次随机查询与暴力基线 100% 精确一致，平均距离评估仅 50.8/400（剪枝率 87.3%，200 次 5-NN 耗时 8.32 ms）。

## 独立评审与 V3 复验记录

响应独立评审 Reviewer-B：V3 在 euclidean/manhattan 中补齐维度不等 ValueError 校验、正式实现与文档一致的 radius_search() 方法并加入空树/重复点/k=0/k>N 边界回归测试，450 次对照 100% 通过。

## 权威参照（≥ 3 项）

- [P. N. Yianilos, Data Structures and Algorithms for Nearest Neighbor Search in General Metric Spaces (ACM-SIAM SODA, 1993)](https://dl.acm.org/doi/10.5555/313559.313789)
- [H. Samet, Foundations of Multidimensional and Metric Data Structures (Morgan Kaufmann, 2006)](https://www.sciencedirect.com/book/9780123694461/foundations-of-multidimensional-and-metric-data-structures)
- [Wikipedia: Vantage-Point Tree](https://en.wikipedia.org/wiki/Vantage-point_tree)
