# P13 · FIFO Push-Relabel vs Dinic / Edmonds-Karp 稀疏与稠密网络最大流探索实验

- **项目 ID**：`push-relabel-vs-dinic-edmonds-karp-maxflow-lab--gem70s4--p13`
- **所属批次**：`20261231-gem-70s4`（阶段 `V3` · 状态 `已完成`）
- **分类**：D · 探索性算法基准、可证伪假设与统计实验
- **入口文件**：`run_experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方结论**：`部分成立`

## 项目概述

探索研发项目（12 种子，df=11 配对 t 检验，严格断言三算法最大流值全等）：检验在纯 Python 环境下，Dinic 是否在稀疏网格（V=100）占优而朴素 FIFO Push-Relabel 在稠密 ER 图（V=65, p=0.32）反超。实测 Dinic 在两类拓扑下均显著最快：稀疏图 0.31 ms vs EK 0.42 ms (t=+4.93) / PR 3.27 ms (t=+2.99)；稠密图 1.12 ms vs EK 1.97 ms (t=+5.90) / PR 12.38 ms (t=+5.67)，表明未配 gap/global relabeling 启发式的朴素 PR 在纯 Python 常数因子下落后。官方结论：部分成立。

## 实验结果图表

![实验结果对比图](results_chart.png)

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,104 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）一致评 PASS：三算法最大流输出全等断言严格、4 组配对 t 检验全显著、图表清晰无遮挡、官方结论「部分成立」诚实准确。
- **V3**：保留经三名独立评审员一致通过的 V1/V2 实现与图表，完成全库元数据与合规校验。

## 权威参考参照

- [Dinic, E. A. (1970) — Algorithm for Solution of a Problem of Maximum Flow in a Network with Power Estimation, Soviet Math. Dokl. 11](https://en.wikipedia.org/wiki/Dinic%27s_algorithm)
- [Goldberg, A. V. & Tarjan, R. E. (1988) — A New Approach to the Maximum-Flow Problem, JACM 35(4), 921–940](https://doi.org/10.1145/48014.61051)
- [Cherkassky, B. V. & Goldberg, A. V. (1997) — On Implementing Push-Relabel Method for the Maximum Flow Problem, Algorithmica 19](https://doi.org/10.1007/PL00009180)
