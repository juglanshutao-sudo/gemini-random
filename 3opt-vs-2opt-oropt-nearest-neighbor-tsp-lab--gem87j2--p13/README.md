# P13 — 3-Opt vs 2-Opt、Or-Opt 与最近邻 TSP 局部搜索质量-延迟权衡探索实验室

- **项目 ID**: `3opt-vs-2opt-oropt-nearest-neighbor-tsp-lab--gem87j2--p13`
- **批次**: `20270101-gem-87j2` | **分类**: `D` (探索研发与对照基准实验室) | **状态**: `已完成 (V3)`
- **入口文件**: `experiment.py` | **独立评审**: `3 名`
- **探索研发官方结论**: `部分成立`

## 概述

12 种子（N=36 城市，含均匀、4 簇聚簇与 6×6 扰动网格三工况，df=11）TSP 局部搜索对照实验：均匀工况下 3-Opt 平均较 NN 缩短 16.71%，环绕修复后的 Or-Opt 达 16.61%（几乎追平 3-Opt），2-Opt 为 14.68%，但 3-Opt 相对 2-Opt 的路径缩短未达 p<0.05 统计显著（H1_t=1.89 < 2.201，H2_grid_t=1.47）；与此同时 3-Opt 耗时达 2-Opt 的 18.97×（6.00ms vs 0.316ms, t=11.30）。官方结论：部分成立。

## 12 种子对照实验图表

![基准实验三联图](benchmark_plot.png)

完整 12 种子逐项原始统计结果与配对 $t$ 检验（$df=11, t_{\text{crit}}=2.201$）见同目录 `results.json`，复现命令：`python3 experiment.py`。

## 验证与 V3 迭代记录

- **实测验证**: 12 种子复现通过；verdict=部分成立（H1_t=1.89 否证，H2_grid_t=1.47 否证，H3 耗时比 18.97× / t=11.30 成立）。
- **V3 修复与复验**: 根据 3 名独立评审意见修复：将 or_opt() 的起止切片循环改为全环模运算环绕提取（旋转不变邻域），修复后 Or-Opt 在均匀工况下改善率由 14.6% 跃升至 16.61%（几乎追平 3-Opt 16.71%），重跑 12 种子并视觉复验图表。

## 参考来源

- [Lin, S. (1965) — Computer Solutions of the Traveling Salesman Problem, Bell System Technical Journal 44(10): 2245-2269](https://doi.org/10.1002/j.1538-7305.1965.tb04146.x)
- [Or, I. (1976) — Traveling Salesman-Type Combinatorial Problems and Their Relation to the Logistics of Regional Blood Banking, PhD Thesis, Northwestern University](https://www.proquest.com/docview/302819194)
- [Johnson, D. S. & McGeoch, L. A. (1997) — The Traveling Salesman Problem: A Case Study in Local Optimization](https://doi.org/10.1007/978-3-642-58474-9_1)
