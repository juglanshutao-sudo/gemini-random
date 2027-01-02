# Powersort vs Timsort 合并策略 / 自底向上归并 / 三路快排对照实验

- **项目 ID**: `powersort-vs-timsort-mergesort-quicksort-lab--gem110h7--p11`
- **批次**: `20270102-gem-110h7`（槽位 `P11`，类别 `D · 探索研发与统计对照实验`）
- **入口文件**: `experiment.py`
- **探索研发项目**: 是
- **真实需求证据**: 否
- **独立评审人数**: 3 名独立只读子智能体
- **官方结论标签**: **【成立】**

## 项目概述

12 独立种子可复现实验（N=6,000，偏态分段有序 vs 均匀随机，df=11, t_crit=2.201）：在偏态分段有序数据上，Powersort 归并拷贝/交换次数均值 34,204 显著低于 Timsort 策略（35,496, t=-3.73）与自底向上归并（75,968, t=-15.74），比较次数 33,774 显著低于三路快排（86,833, t=-17.54）；均匀随机数据上移动次数亦显著低于自底向上归并（67,823 vs 75,968, t=-466.34），但纯 Python node_power 计算使均匀随机墙钟耗时略高（11.82 ms vs 10.12 ms）。官方结论：【成立】。

## 探索实验与图表

本实验采用 12 独立随机种子（`101..112`）与配对 $t$ 检验（$df=11, t_{\text{crit}}=2.201$），原始汇总指标见 `results.json`，基准对照图见 `benchmark_plot.png`。

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 3 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 应用 3 名独立评审意见：在 node_power 中添加 0 <= a < b < 2n 严格断言；将图 1 纵轴透明标注为 Copies / Swap-Moves；在文档与结果分析中完整披露均匀随机场景下 Powersort 纯 Python 墙钟耗时略高于自底向上归并的工程权衡，复跑 12 种子并视觉复检图表。

## 权威参照（≥3）

- [Munro & Wild (2018): Nearly-Optimal Mergesorts: Fast, Practical Sorting Methods That Optimally Adapt to Existing Runs (ESA 2018)](https://arxiv.org/abs/1805.04154)
- [CPython PR / Issue: Replace Timsort merge policy with Powersort (Python 3.11+)](https://github.com/python/cpython/blob/main/Objects/listsort.txt)
- [Auger, Jugé, Nicaud & Pivoteau (2018): On the Worst-Case Complexity of TimSort (ESA 2018)](https://arxiv.org/abs/1805.08612)
