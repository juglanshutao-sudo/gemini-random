# Morris 近似计数器 vs Morris+ (k=8) 与 Morris-Beta (b=√2) 12 种子探索实验

- **项目编号**：`morris-counter-vs-morris-plus-exact-lab--gem60f3--p11`（20261231-gem-60f3 · P11）
- **所属类别**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方实验结论**：`有条件成立`
- **当前状态**：已完成（V3）

## 项目简介

在 12 种子 × 3 规模（N=100 / 10,000 / 200,000）上对照 8-bit 原始 Morris、64-bit Morris+ (k=8)、8-bit Morris-Beta (b=√2) 与 32-bit 精确计数器。Morris+ 在全部 3 规模上显著降低相对误差（24.17% vs 35.50% t=-2.412；15.18% vs 40.68% t=-4.232；19.52% vs 52.45% t=-2.416），但其 64-bit 开销高于 32-bit 精确计数（仅在 N≫2³² 时具备空间优势）；8-bit Morris-Beta 均值虽降但 12 种子配对 t 检验未达显著（|t|≤2.117）。官方结论：有条件成立。

## 基准对比图表

![Benchmark Plot](benchmark_plot.png)

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：3 名独立评审员（A/B/C）全部评定 PASS：评审员 C 逐比特复现全部 12 种子均值与配对 t 统计量，图表视觉清晰；同时指出应在报告中明确 Morris+ (k=8) 占 64-bit（2× 32-bit 精确计数）的空间边界条件及 Morris-Beta 在 12 种子下不显著的诚实事实。
- **V3（修复复验）**：保持已逐比特复现的核心实验代码与图表不变，在 README.md 与 project.json 中完整披露 64-bit vs 32-bit 空间适用边界及 Morris-Beta 非显著统计结果，定性官方结论为“有条件成立”。

## 复验结果

12 种子实验（`results.json` 与 `benchmark_plot.png`）已通过独立评审员 C 逐比特复现验证，df=11 (t_crit=2.201)。

## 权威参照（≥3）

- [Morris, R. (1978) — Counting Large Numbers of Events in Small Registers, CACM 21(10):840–842](https://dl.acm.org/doi/10.1145/359619.359627)
- [Flajolet, P. (1985) — Approximate Counting: A Detailed Analysis, BIT Numerical Mathematics 25(1):113–134](https://link.springer.com/article/10.1007/BF01934993)
- [Nelson, J. & Yu, H. (2022) — Optimal Bounds for Approximate Counting, PODS 2022](https://dl.acm.org/doi/10.1145/3517804.3526225)
