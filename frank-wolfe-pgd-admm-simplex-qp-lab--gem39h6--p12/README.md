# 单纯形约束二次规划（FISTA/ADMM/PGD/Away-FW/FW）12 种子对照实验室

- **批次 / 槽位**：`20261231-gem-39h6` / `P12`
- **类别**：D（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审**：3 人次（已完成 V0—V3 闭环）

## 项目摘要

在 12 种子病态单纯形约束 QP（d=40, m=60, κ=150, 统一质心初始化 1/d, 独立 SLSQP 真值 f*, 80 步迭代）上对比 5 种一阶/分裂求解器。FISTA 均值 log10(gap)=-14.77 显著优于 PGD（-7.64, t=23.51）、Away-Step FW（-7.74, t=14.30）与 Vanilla FW（-3.07, t=69.04），但与预分解 Cholesky 的 ADMM（-14.60, t=1.67）无显著差异。官方结论：有条件成立。

## 官方结论

**有条件成立**

![Benchmark Plot](./benchmark_plot.png)

## V3 评审修复与复验

V2 3 名独立评审指明 3 项 MAJOR：迭代 200 步触底 1e-14 夹断、自指 FISTA 真值、初始化不对称及缺少 ADMM；V3 全面重构补齐 ADMM（5 求解器）、统一质心 1/d 初值、改用独立 SciPy SLSQP 求解 f* 并在第 80 步评估，结论诚实更新为「有条件成立」。

## 权威参照

- [Lacoste-Julien, S. & Jaggi, M. (2015) — On the Global Linear Convergence of Frank-Wolfe Optimization Variants, NeurIPS](https://arxiv.org/abs/1511.05932)
- [Beck, A. & Teboulle, M. (2009) — A Fast Iterative Shrinkage-Thresholding Algorithm (FISTA), SIAM J. Imaging Sci.](https://epubs.siam.org/doi/10.1137/080716542)
- [Boyd, S. et al. (2011) — Distributed Optimization and Statistical Learning via ADMM, Foundations and Trends in ML](https://stanford.edu/~boyd/papers/admm_distr_stats.html)
