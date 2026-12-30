# 二维多峰黑盒贝叶斯优化（GP-EI/GP-UCB/GP-PI/Random）12 种子对照实验室

- **批次 / 槽位**：`20261231-gem-39h6` / `P15`
- **类别**：D（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审**：3 人次（已完成 V0—V3 闭环）

## 项目摘要

在 12 种子随机平移二维 Branin-Hoo（25 次评估预算，精确连续真值 f*=0.39788736，共享 40×40 候选池，标准化 ξ=0.01·σ_y）上对比 4 种策略。GP-EI 均值简单遗憾 0.352 显著优于随机搜索（1.495, t=2.74），但未显著优于 GP-UCB（0.643, t=1.67）且劣于更偏利用的 GP-PI（0.078, t=-1.77；GP-PI 对随机 t=3.37）。官方结论：部分成立。

## 官方结论

**部分成立**

![Benchmark Plot](./benchmark_plot.png)

## V3 评审修复与复验

V2 独立评审指出 2 项 MAJOR：离散网格 f* 泄漏偏差与未标准化的原始尺度 ξ=0.01；V3 改为精确连续全局最小值 f*=0.39788736、统一随机搜索与 BO 共享候选池并采用标准化 ξ=0.01·σ_y，重跑复验后「部分成立」结论稳健。

## 权威参照

- [Shahriari, B. et al. (2016) — Taking the Human Out of the Loop: A Review of Bayesian Optimization, Proc. IEEE](https://ieeexplore.ieee.org/document/7352306)
- [Jones, D. R. et al. (1998) — Efficient Global Optimization of Expensive Black-Box Functions, J. Global Optim.](https://link.springer.com/article/10.1023/A:1008306431147)
- [Srinivas, N. et al. (2010) — Gaussian Process Optimization in the Bandit Setting (GP-UCB), ICML](https://arxiv.org/abs/0912.3995)
