# Elastic Sketch (SIGCOMM 2018) 弹性草图 vs CMS / Space-Saving / 精确计数对照实验

- **项目 ID**: `elastic-sketch-vs-cms-spacesaving-exact-lab--gem110h7--p15`
- **批次**: `20270102-gem-110h7`（槽位 `P15`，类别 `D · 探索研发与统计对照实验`）
- **入口文件**: `experiment.py`
- **探索研发项目**: 是
- **真实需求证据**: 否
- **独立评审人数**: 3 名独立只读子智能体
- **官方结论标签**: **【有条件成立】**

## 项目概述

12 独立种子等内存预算（16,384 B）可复现实验（N=40,000 Zipf(α=1.2)，df=11）：Elastic Sketch 重流 Top-50 ARE=0.87%、全流 AAE=4.23、更新耗时 10.46 ms，在精度上大幅击败等预算 CMS（ARE=2.72%, t=-14.36; AAE=21.74, t=-36.72）；Space-Saving 精度更高（ARE=0.012%, t=+10.02; AAE=3.59, t=+8.18），但因 O(k) 线性扫描最小桶耗时达 61.25 ms（比 Elastic 慢 5.86×）。官方结论：【有条件成立】。

## 探索实验与图表

本实验采用 12 独立随机种子（`101..112`）与配对 $t$ 检验（$df=11, t_{\text{crit}}=2.201$），原始汇总指标见 `results.json`，基准对照图见 `benchmark_plot.png`。

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 3 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 根据 3 名独立评审意见：在元信息与 README 中完整披露 Space-Saving 在 Top-50 ARE 与全流 AAE 上均显著优于 Elastic Sketch，且 61.25 ms 耗时源于原型实现采用 O(k) 线性 min() 扫描（若改用 Stream-Summary 链表结构可降至 O(1) 摊还），结论【有条件成立】严谨无误。

## 权威参照（≥3）

- [Yang et al. (2018): Elastic Sketch: Adaptive and Fast Network-wide Measurements (ACM SIGCOMM 2018)](https://dl.acm.org/doi/10.1145/3230543.3230544)
- [Metwally, Agrawal & El Abbadi (2005): Efficient Computation of Frequent and Top-k Elements in Data Streams (Space-Saving, ICDT 2005)](https://link.springer.com/chapter/10.1007/978-3-540-30570-5_27)
- [Cormode & Muthukrishnan (2005): An Improved Data Stream Summary: The Count-Min Sketch](https://doi.org/10.1016/j.jalgor.2003.12.001)
