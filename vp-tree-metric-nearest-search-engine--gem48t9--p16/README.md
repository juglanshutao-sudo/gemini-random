# VP-Tree（Vantage-Point 树）欧氏度量空间精确 k-NN 剪枝检索引擎与基准器

- **项目编号**：`vp-tree-metric-nearest-search-engine--gem48t9--p16`（Batch 48 / `20261231-gem-48t9` / `P16`）
- **类别**：E. 经典度量空间数据结构与检索引擎
- **入口文件**：`vp_tree.py`
- **探索研发**：否 | **真实需求证据**：否 | **独立评审数**：1

## 项目简介

零依赖 Python 实现的欧氏度量空间 VP-Tree 精确 k-NN 剪枝检索引擎与暴力基准对照器，4D n=1500 下 k=1 剪枝率 94.08%（约 15–17× 加速）、k=5 剪枝率 87.40%（约 7–8× 加速）。

## V0—V3 迭代与评审修复记录

- **V0**：检索历史 752 项作品目录确认零主题重叠，在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型与对应验证脚本/12 种子对照实验。
- **V2**：接受 1 名独立只读评审员审计。
- **V3**：采纳独立评审 #2 修复：堆元素改为 (-d, -node.idx) 严格对齐暴力搜索同距升序索引决胜规则、增加欧氏维度一致性校验与重复点全等回归断言，自测全过。

## 真实权威参照

- [P. N. Yianilos, Data Structures and Algorithms for Nearest Neighbor Search in General Metric Spaces (SODA 1993)](https://dl.acm.org/doi/10.5555/313559.313789)
- [J. K. Uhlmann, Satisfying General Proximity/Similarity Queries with Metric Trees (IPL, 1991)](https://www.sciencedirect.com/science/article/pii/002001909190074R)
- [Wikipedia: Vantage-point tree](https://en.wikipedia.org/wiki/Vantage-point_tree)
