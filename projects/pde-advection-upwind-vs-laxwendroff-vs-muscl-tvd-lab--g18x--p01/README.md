# 1D 周期平流 PDE 数值格式对比实验室 (Upwind vs Lax-Wendroff vs MUSCL-TVD vs Spectral FFT)

- **槽位 / 批次**: `P01` / `20261230-g18x`
- **分类**: `F` | **探索研发**: `是` | **真实需求**: `否`
- **入口**: `src/run_benchmark.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `passed_real_png_visual_inspection`）

## 简介

在同一非整网格位移周期平流基准（T=0.37, CFL=0.8, N=64..1024）下，定量对比一阶迎风（Upwind）、二阶 Lax-Wendroff、三种通量限制器 MUSCL-TVD（Minmod/VanLeer/Superbee）以及 Spectral FFT 在光滑高斯波收敛阶、间断方波总变差超额量 ΔTV、过冲与单线程耗时上的权衡。

## 核心机制

采用非整周期终点 T=0.37 避免 FFT 精确周期对齐幻觉；联合计算光滑区对数回归收敛阶 p、方波区 TVD 总变差增量 ΔTV 及最大过冲幅度，并按统一单线程计时。

## V2–V3 实测结果与验收结论

光滑高斯收敛阶实测：Lax-Wendroff 达到精确二阶（p=2.002, R²=0.9999），MUSCL-VanLeer p=1.753（R²=0.9999），Minmod p=1.600，Superbee p=1.526，Upwind p=0.954。间断方波（N=256）实测：MUSCL-Superbee（L2=0.0449, ΔTV=0.0, overshoot=0.0, 2.870 ms）以零振荡保持最锐利间断；Lax-Wendroff 出现显著色散振荡（ΔTV=0.9877, overshoot=0.1735）；Spectral FFT 虽仅耗时 0.018 ms（L2=0.0286），但吉布斯振荡高达 ΔTV=4.0544（Lax-Wendroff 的 4.1×，overshoot=0.1280）。

## V2 独立对抗评审整改摘要

- 将终点时间改为非整位移 T=0.37 消除数值格式偶合对齐偏差。
- 补齐 Spectral FFT 与三类限制器（Minmod/VanLeer/Superbee）的 ΔTV、过冲与单线程中位数耗时对比。
- 优化三联图图例排布与坐标标注，经 view_file 实图复验无遮挡、无裁切。

## 参考项目与文献

- https://www.cambridge.org/core/books/finite-volume-methods-for-hyperbolic-problems/97D5D1ACB1926DA1D4D52EAD6909E2B9
- https://epubs.siam.org/doi/10.1137/0721062
- https://www.semanticscholar.org/paper/Systems-of-conservation-laws-Lax-Wendroff/02541eff61f72cb96cd3b5421e4aad5c22a7e712
- https://epubs.siam.org/doi/10.1137/1.9780898719598
