# 图着色启发式：DSATUR vs Welsh-Powell vs 贪心 12 种子实验室

- **项目 ID**：`graph-coloring-dsatur-vs-welsh-powell-greedy-lab--gem24e1--p12`
- **批次**：`20261230-gem-24e1`（槽位 `P12`）
- **类别**：E · 探索研发与算法实证实验
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3） · 独立评审数：3

## 项目概述

在 12 种子 Erdős-Rényi ER(60,0.25)、随机重排顶点的 Barabási-Albert BA(60,m=4) 与植入 4 色图 Planted-4(60) 上对比自然贪心、Welsh-Powell 与 DSATUR。V3 修复 BA 顶点构造序泄漏后，DSATUR 在全部三类图上均严格优于两个基线（ER: 7.250 vs 7.917/8.750；BA: 5.083 vs 5.833/7.083；Planted-4: 4.000 vs 8.083/8.667）；官方结论：成立。

## 官方研究结论

- **结论标签**：`成立`（经 3 名独立评审审计，12 种子确定性复现）
- **图表与数据**：参见同目录 `results.json` 与 `benchmark_plot.png`

## V0—V3 迭代摘要

- **V0**：完成与历史 368 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成实现与自动化自测/实验验证。
- **V2**：接受 3 名独立只读评审审计。
- **V3**：修复 CRITICAL 级别 BA(60,m=4) 顶点构造退化序泄漏（生成后随机置换顶点标号），补充运行时间标准差与误差棒并修复图例留白，12 种子复验后结论诚实更新为成立。

## 权威参考资料

- [D. Brélaz (1979) — New Methods to Color the Vertices of a Graph (CACM, DSATUR)](https://dl.acm.org/doi/10.1145/359094.359101)
- [D. J. A. Welsh & M. B. Powell (1967) — An Upper Bound for the Chromatic Number of a Graph](https://academic.oup.com/comjnl/article/10/1/85/384094)
- [R. Lewis (2021) — Guide to Graph Colouring (Springer)](https://link.springer.com/book/10.1007/978-3-030-81054-2)
