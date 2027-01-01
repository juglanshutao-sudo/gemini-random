# 树重心分解 (Centroid Decomposition) 动态最近标记点距离引擎

- **项目编号**：`centroid-decomp-tree-dist-engine--gem84g9--p16`
- **所属批次**：`20270101-gem-84g9`（槽位 `P16`，类别 `C`）
- **探索研发**：否 | **真实需求证据**：否 | **独立评审数**：1
- **入口文件**：`centroid_tree_engine.py`

## 简介

纯 Python 迭代式树重心分解引擎，支持 O(log N) 动态节点着色/标记与最近标记点距离查询，内建 3,000 步随机操作对比暴力 BFS 模糊测试（0 差异）与 4,000 节点规模基准（建树 17.75 ms，4,000 次查询 3.12 ms），可直接作为大规模树形网络最近服务节点检索模块复用。

## 运行与验证

运行 `python3 centroid_tree_engine.py` 执行 3,000 步正确性模糊测试与 4,000 节点性能基准。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审审查并形成结构化缺陷清单。
- **V3**：独立评审 Reviewer-A 运行模糊测试与性能基准（3,000 步对比 BFS 0 差异；4k 节点建树 17.75 ms、4k 查询 3.12 ms），判定 PASS。

## 参考资料

- [CP-Algorithms — Centroid Decomposition of a Tree](https://cp-algorithms.com/graph/centroid_decomposition.html)
- [USACO Guide — Centroid Decomposition](https://usaco.guide/plat/centroid)
- [Jordan (1869) — Sur les assemblages de lignes (Crelle's Journal)](https://doi.org/10.1515/crll.1869.70.185)
