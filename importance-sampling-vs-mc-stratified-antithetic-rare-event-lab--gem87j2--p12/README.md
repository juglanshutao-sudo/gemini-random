# P12 — 指数倾斜重要性采样 (Importance Sampling) vs 粗蒙特卡洛、对偶与分层采样稀有事件探索实验室

- **项目 ID**: `importance-sampling-vs-mc-stratified-antithetic-rare-event-lab--gem87j2--p12`
- **批次**: `20270101-gem-87j2` | **分类**: `D` (探索研发与对照基准实验室) | **状态**: `已完成 (V3)`
- **入口文件**: `experiment.py` | **独立评审**: `3 名`
- **探索研发官方结论**: `有条件成立`

## 概述

12 种子（N=4000, df=11）稀有事件概率估计对照实验：极端稀有高斯和（d=8, p=1.105e-5）中指数倾斜 IS 将相对 RMSE 由粗 MC 的 100.0% 降至 3.65%（降低 27.4×，t=138.41）；中等尾部（Z>2.5）IS 相对误差仍显著优于粗 MC（t=4.46）；但在对抗性重尾 Student-t3（T>5）中误用轻尾高斯提议导致有效样本比 ESS/N 崩塌至 0.39%（<5%），IS 相对 RMSE 恶化至 20.32%，显著劣于分层采样 0.70%（t=13.55）。官方结论：有条件成立。

## 12 种子对照实验图表

![基准实验三联图](benchmark_plot.png)

完整 12 种子逐项原始统计结果与配对 $t$ 检验（$df=11, t_{\text{crit}}=2.201$）见同目录 `results.json`，复现命令：`python3 experiment.py`。

## 验证与 V3 迭代记录

- **实测验证**: 12 种子复现通过；verdict=有条件成立（H1_t=138.41，H2_t=4.46，H3 对抗重尾 ESS=0.39% / t=13.55 确认失效边界）。
- **V3 修复与复验**: 根据 3 名独立评审意见修复：将 Panel B 柱顶标签偏移量调增至 +0.30 使 '1.25%' 与误差棒彻底分离，重跑 12 种子并视觉复验图表零重叠。

## 参考来源

- [Owen, A. B. (2013) — Monte Carlo Theory, Methods and Examples, Chapter 9: Importance Sampling](https://artowen.su.domains/mc/)
- [Siegmund, D. (1976) — Importance Sampling in the Monte Carlo Study of Sequential Tests, Annals of Statistics 4(4): 673-684](https://doi.org/10.1214/aos/1176343541)
- [Asmussen, S. & Glynn, P. W. (2007) — Stochastic Simulation: Algorithms and Analysis, Springer](https://doi.org/10.1007/978-0-387-69033-9)
