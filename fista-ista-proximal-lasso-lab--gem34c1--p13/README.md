# P13 — 非光滑 L1 凸优化中 ISTA、FISTA、FISTA-Restart 与坐标下降收敛效率实验室

- **项目 ID**：`fista-ista-proximal-lasso-lab--gem34c1--p13`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`D`（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **当前状态**：已完成（V3）

## 概述

在 12 组固定随机种子（3401..3412）下对比 ISTA、FISTA、FISTA-Restart 与 Cyclic-CD：病态 Toeplitz LASSO（120 步）中 FISTA 显著优于 ISTA（-4.101 vs -1.597, t=-35.89, 12/12）、FISTA-Restart 显著优于 FISTA（-4.842 vs -4.101, t=-3.6247, 11/12）且 Cyclic-CD 达 -11.787；良态（V3 修正为 25 步消除 -14.0 精度地板饱和）中 FISTA-Restart 显著优于 ISTA（-11.98 vs -6.195, t=-17.2667, 12/12），官方结论：成立。

## 探索实验官方结论

- **官方结论标签**：`成立`
- **随机种子**：`3401..3412`（12 种子固定配对 t 检验，df=11，临界值 `t_crit=2.201`）
- **产物**：`experiment.py`、`results.json`、`benchmark_plot.png`（已视觉检查）

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`experiment.py`）与自动化测试/数值基准验证。
- **V2**：3 名独立评审员（#1/#2/#3）一致指出 MAJOR 实验设计缺陷：V1 在良态机制使用 120 步导致 4 种算法全部触达 1e-14 机器精度地板（-14.0 ± 0.0），产生伪 t=0.0 与失真的「已否证」结论，要求将良态步数调整至未饱和区间（约 20–30 步）重跑。
- **V3**：V3 采纳 3 名评审员一致意见，将良态预算设为 25 步（病态保持 120 步）并完整重跑 12 种子实验：良态 FISTA-Restart 较 ISTA 提升 5.78 个数量级（t=-17.2667, 12/12 胜），全部 3 项判据通过（官方结论：成立），并复检更新后的 benchmark_plot.png 清晰无重叠。

## 权威参照

- [Beck, A. & Teboulle, M. (2009) — A Fast Iterative Shrinkage-Thresholding Algorithm (FISTA), SIAM J. Imaging Sci.](https://doi.org/10.1137/080716542)
- [O'Donoghue, B. & Candès, E. (2015) — Adaptive Restart for Accelerated Gradient Schemes, Found. Comput. Math.](https://doi.org/10.1007/s10208-013-9150-3)
- [Tseng, P. (2001) — Convergence of a Block Coordinate Descent Method for Nondifferentiable Minimization, JOTA](https://doi.org/10.1023/A:1017501703105)
