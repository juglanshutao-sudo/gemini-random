# 自组织链表在线启发式：MTF vs Transpose、FreqCount 与 Static 12 种子探索实验

- **项目 ID**：`self-organizing-list-mtf-transpose-fc-lab--gem58d1--p11`
- **所属批次**：`20261231-gem-58d1`（槽位 `P11`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`3`
- **官方实验结论**：`有条件成立`

## 项目简介

在 12 种子（N=128 键、4,000 次访问）3 类访问流上对比 Move-to-Front、Transpose、FreqCount 与 Static 基线。实测局部突发流（temporal_burst）下 MTF 平均探查步数 15.569 显著优于 FreqCount 29.253（t=-36.1532）；稳态 Zipf(s=1.2) 下 MTF 22.904 显著劣于 FreqCount 17.606（t=65.1193）；均匀流下 MTF 64.595 与 Static 64.626 无显著差异（t=-0.1858）。官方结论：有条件成立。

## 实测与验收结果

- 12 种子复跑 PASS：Burst MTF `15.569` vs FC `29.253` (`t=-36.1532`)；Zipf MTF `22.904` vs FC `17.606` (`t=65.1193`)；官方结论 `有条件成立`。

## 实验可视化图表

![Benchmark Plot](benchmark_plot.png)

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）全部 PASS：逐比特复现 12 种子统计与配对 t 检验，认可“有条件成立”诚实判定；评审员 B 建议清理第 142 行冗余 `if False else` 死代码。
- **V3**：移除第 142 行冗余三元死代码，重跑 12 种子实验并复验 `results.json` 与 `benchmark_plot.png` 数据完全一致。

## 权威参照（≥ 3 项）

- [Sleator, D. D. & Tarjan, R. E. (1985) — Amortized Efficiency of List Update and Paging Rules, CACM 28(2)](https://dl.acm.org/doi/10.1145/2786.2793)
- [Bentley, J. L. & McGeoch, C. C. (1985) — Amortized Analyses of Self-Organizing Sequential Search Heuristics, CACM 28(4)](https://dl.acm.org/doi/10.1145/3341.3349)
- [Albers, S. & Westbrook, J. (1998) — Self-Organizing Data Structures, Online Algorithms (LNCS 1442)](https://link.springer.com/chapter/10.1007/BFb0029563)
