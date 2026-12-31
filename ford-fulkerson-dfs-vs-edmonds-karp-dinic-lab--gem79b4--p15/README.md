# Ford-Fulkerson (DFS) vs Edmonds-Karp (BFS) vs Dinic 最大流算法探索评测

- **项目编号**: `ford-fulkerson-dfs-vs-edmonds-karp-dinic-lab--gem79b4--p15`
- **所属批次**: `20270101-gem-79b4` (`P15`, 类别 `E`)
- **探索研发**: 是 | **真实需求证据**: 否 | **独立评审数**: 3
- **官方结论标签**: **部分成立**

## 项目简介
12 种子可复现最大流算法对照实验（全部 36 组实例最大流结果严格相等），真实结论为「部分成立」：Dinic 在多层 DAG 上快于 FF 14.3×（0.6832 ms vs 9.7947 ms, t=-32.445）且快于 EK 10.3×（t=-30.804），在稠密图上快于 FF 8.2×（t=-16.805），但在仅需 ~16 次增广的稀疏 14×14 网格图上，FF-DFS 以 0.4118 ms 反超 Dinic（0.9138 ms）。

## 可证伪假设与失败判据
- **假设**: 假设 H1：在稠密随机图（n=110）、多层有向无环图（n=146）与 14×14 二维网格流网络（n=196）上，Dinic 阻塞流算法在运行时间上全面显著快于 Ford-Fulkerson (DFS) 与 Edmonds-Karp (BFS)。
- **失败判据**: 若 Dinic 在深层/多增广路径网络上显著领先，但在增广路径极少的稀疏 2D 网格图上因层次图重建开销反而不如直接 DFS，则按实际胜出维度诚实判定「部分成立」或「有条件成立」。
- **12 种子实测结论**: `部分成立`（详见 `results.json` 与 `benchmark_plot.png`）

## 验证与运行方式
- 入口文件: `experiment.py / results.json / benchmark_plot.png`
- 验证命令: `python3 experiment.py`

## V2 独立评审与 V3 修复复验
三名独立评审（Reviewer-A/B/C）均指出旧菱形图节点索引冲突与微小规模计时噪声 → V3 已升级为真递归 DFS、消除所有自环、将基准规模提升至 n=110/146/196（含经典 14×14 网格最小割网络）并重新生成图表。

## 权威参照
- [Dinic (1970) — Algorithm for solution of a problem of maximum flow in networks with power estimation](https://en.wikipedia.org/wiki/Dinic%27s_algorithm)
- [Edmonds & Karp (1972) — Theoretical Improvements in Algorithmic Efficiency for Network Flow Problems (JACM)](https://dl.acm.org/doi/10.1145/321694.321699)
- [CP-Algorithms — Maximum Flow (Ford-Fulkerson, Edmonds-Karp, Dinic)](https://cp-algorithms.com/graph/dinic.html)
