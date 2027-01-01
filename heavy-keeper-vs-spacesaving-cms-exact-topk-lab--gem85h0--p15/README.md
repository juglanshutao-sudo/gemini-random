# 探索研发：HeavyKeeper 指数衰减 vs Space-Saving / CMS-MinHeap Top-K 基准

- **项目编号**：`P15` / `heavy-keeper-vs-spacesaving-cms-exact-topk-lab--gem85h0--p15`
- **所属批次**：`20270101-gem-85h0`（独立工作分支 `batch/20270101-gem-85h0`）
- **类别**：`D`（探索研发）
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方实验结论**：`有条件成立`

## 简介

在 64 桶预算、Zipf α=1.2 数据流与 12 随机种子下对比 HeavyKeeper (b=1.08)、Space-Saving、CMS-MinHeap（另含 K=20 辅助堆）与 Exact Top-20。实测 HeavyKeeper 显著击败 CMS-MinHeap（F1 92.9% vs 25.8% t=+24.10; Full ARE 19.7% vs 88.9% t=-10.65），但在同桶预算下频率误差显著劣于 Space-Saving（ARE 19.7% vs 13.5%, t=+3.80；Matched ARE 13.7% vs 4.3%），官方结论：有条件成立。

## 迭代与复验记录（V0–V3）

- **V0**：完成立项登记、历史零重叠查重与最小原型骨架。
- **V1**：实现完整功能并执行自动化自测 / 12 种子可复现实验。
- **V2**：完成 3 名独立评审审查并定位边界缺陷。
- **V3**：经 3 名独立评审（Reviewer-A/B/C）交叉复核；V3 采纳建议改用标准调和平均 F1 公式、新增 matched_are 指标并在 results.json 明确披露 CMS-MinHeap 的 K=20 辅助堆开销，视觉复检 PASS。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## 权威参照

- [Yang et al. (2018) — HeavyKeeper: An Accurate Algorithm for Finding Top-k Elephant Flows (USENIX ATC)](https://www.usenix.org/conference/atc18/presentation/yang)
- [Metwally, Agrawal & El Abbadi (2005) — Efficient Computation of Frequent and Top-k Elements in Data Streams (Space-Saving)](https://doi.org/10.1007/978-3-540-30570-5_27)
- [Cormode & Muthukrishnan (2005) — An Improved Data Stream Summary: The Count-Min Sketch](https://doi.org/10.1016/j.jalgor.2003.12.001)
