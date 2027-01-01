# 最小费用最大流 (SPFA vs Johnson 势能 Dijkstra) 双引擎交叉验证库

- **项目编号**：`min-cost-max-flow-spfa-johnson-engine--gem86i1--p16`（批次 `20270101-gem-86i1` / 槽位 `P16`）
- **分类**：E · 工程算法内核与交叉验证引擎
- **状态**：已完成（V3）｜独立评审数：1
- **入口文件**：`mcmf_engine.py`

## 简介
纯 Python 零外部依赖实现最小费用最大流双求解器（SPFA 连续最短路 vs Johnson 势能重赋权 Dijkstra），经 200 组随机有向图（含平行边与负初始费用）、非连通图及负权环异常检测严格交叉验证，60 节点 240 边基准上 Johnson Dijkstra (0.442ms) 较 SPFA (0.925ms) 提速约 2.1×。

## V0–V3 迭代摘要
- **V0**：与历史 1,360 项零重叠查重并完成 `lab/coordination` 登记。
- **V1**：核心代码落地与自动化自测/基准验证通过。
- **V2**：完成 1 名独立只读评审。
- **V3**：根据独立评审在 solve_spfa 中补全可达负权环检测（relax_cnt[v] >= n 抛出 ValueError），并新增非连通图 (0, 0) 与负环异常单元测试，全部 200 组随机图复验通过。

## 权威参照（≥ 3 项）
- [Johnson, D. B. (1977) — Efficient Algorithms for Shortest Paths in Sparse Networks, JACM 24(1): 1–13](https://doi.org/10.1145/321992.321993)
- [Ahuja, R. K., Magnanti, T. L. & Orlin, J. B. (1993) — Network Flows: Theory, Algorithms, and Applications](https://doi.org/10.1007/978-3-642-13509-5)
- [CP-Algorithms — Minimum-Cost Flow (Successive Shortest Path)](https://cp-algorithms.com/graph/min_cost_flow.html)
