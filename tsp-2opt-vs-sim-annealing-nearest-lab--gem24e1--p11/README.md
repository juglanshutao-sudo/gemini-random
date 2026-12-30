# 欧氏 TSP：最近邻 vs 2-Opt vs 模拟退火 12 种子对比实验室

- **项目 ID**：`tsp-2opt-vs-sim-annealing-nearest-lab--gem24e1--p11`
- **批次**：`20261230-gem-24e1`（槽位 `P11`）
- **类别**：E · 探索研发与算法实证实验
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3） · 独立评审数：3

## 项目概述

在 12 种子均匀分布与 4 簇聚类 N=40 欧氏 TSP 上对比 Nearest Neighbor、2-Opt 与 4500 步模拟退火。V3 实测 2-Opt 相对 NN 稳定缩短路径 19.41%（均匀）与 11.14%（聚类）（H1 成立），但固定温表 4500 步 SA 反而略劣于 2-Opt（-3.02%/-1.45%）且耗时 11.0×/12.6×（H2 未成立）；官方结论：部分成立。

## 官方研究结论

- **结论标签**：`部分成立`（经 3 名独立评审审计，12 种子确定性复现）
- **图表与数据**：参见同目录 `results.json` 与 `benchmark_plot.png`

## V0—V3 迭代摘要

- **V0**：完成与历史 368 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成实现与自动化自测/实验验证。
- **V2**：接受 3 名独立只读评审审计。
- **V3**：修复 sim_annealing 中 j==i+1 退化空操作（改为 j>=i+2），定期重算 tour_len 消除浮点累积误差，并在 h2_pass 中严格强制 10x 耗时约束，重跑 12 种子并复验图表。

## 权威参考资料

- [G. A. Croes (1958) — A Method for Solving Traveling-Salesman Problems (2-Opt)](https://pubsonline.informs.org/doi/abs/10.1287/opre.6.6.791)
- [S. Kirkpatrick, C. D. Gelatt & M. P. Vecchi (1983) — Optimization by Simulated Annealing (Science)](https://www.science.org/doi/10.1126/science.220.4598.671)
- [D. S. Johnson & L. A. McGeoch (1997) — The Traveling Salesman Problem: A Case Study](https://dl.acm.org/doi/10.5555/263693.263700)
