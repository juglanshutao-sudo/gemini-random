# 最小生成树算法：Prim (Binary Heap) vs Kruskal (Union-Find) / Borůvka 探索实验

- **项目 ID**：`prim-vs-kruskal-boruvka-mst-lab--gem77z2--p11`
- **所属批次**：`20270101-gem-77z2`（槽位 `P11`）
- **类别**：`E` — 探索研发与统计基准实验
- **属性标签**：探索研发（官方结论：部分成立）
- **当前阶段**：`V3`（已完成，独立评审数：3）

## 项目简介

12 种子（7701–7712，V=220）可复现实验比较 Prim (heapq)、Kruskal (DSU) 与 Borůvka 在稀疏/中等/稠密随机图上的运行时间与 MST 总权重一致性（12/12 严格相等）。结果显示 Kruskal 依托 C 层 Timsort 在三类密度下均显著快于纯 Python heapq Prim（稠密图 2.359ms vs 3.602ms，t=+19.07），而 Prim 在全部密度下显著快于 Borůvka（t=-10.51~-12.53），故诚实判为「部分成立」。

## 探索实验结论与图表

- **官方结论标签**：`部分成立`
- **实验配置**：12 独立随机种子（7701–7712），配对 t 检验（df=11，t_crit=2.201），原始结果保存在 `results.json`，可视化图表保存在 `benchmark_plot.png`。

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代记录

- **V0**：需求立项、架构设计与参照调研
- **V1**：核心功能/实验脚本与可视化原型实现
- **V2**：自动化单测/12种子基准实验、图表检查与独立评审
- **V3**：三名独立评审一致核验 12 种子配对 t 检验（df=11, t_crit=2.201）、MST 总权重 100% 校验和相等与图表清晰度，保留诚实「部分成立」结论并完成归档。

## 权威参照（≥ 3）

- [Cormen, T. H. et al. — Introduction to Algorithms (CLRS, Ch. 23 Minimum Spanning Trees)](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Prim, R. C. (1957) Shortest Connection Networks and Some Generalizations — Bell System Tech. J.](https://ieeexplore.ieee.org/document/6773228)
- [Kruskal, J. B. (1956) On the Shortest Spanning Subtree of a Graph — Proc. AMS](https://www.ams.org/journals/proc/1956-007-01/S0002-9939-1956-0078686-7/)
