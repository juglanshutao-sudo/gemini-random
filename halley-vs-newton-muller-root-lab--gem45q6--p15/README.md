# Halley 三阶求根法 vs Newton-Raphson、Muller 与割线法（6 次标量评估）探索实验

- **项目编号**：`halley-vs-newton-muller-root-lab--gem45q6--p15`（Batch `20261231-gem-45q6` / `P15`）
- **分类**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在严格 6 次标量函数/导数评估同预算（Halley 2×3、Newton 3×2、Muller 3+3、Secant 2+4）下，对比 4 种经典求根法在高曲率指数根与奇次多项式单根上的 12 种子误差（0/12 截断）。

## 探索实验官方结论

- **官方结论标签**：`有条件成立`（`CONDITIONALLY SUPPORTED`）
- **统计依据**：Under strict 6-scalar-eval parity, Halley wins 3/3 baselines on high-curvature exponential roots, but only 1/3 on odd-cubic roots where vanishing f''(r)=0 grants Newton accidental 3rd-order convergence while Halley pays for f'' evaluations.
- **产物文件**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 3 份独立子智能体严格评审。
- **V3**：V3 按 3 名独立评审意见将 Muller 初始模板改为非偷窥区间 [x0, x0+0.04, x0+0.08] 并保留复数迭代算术，同时在结论中精确归因奇次多项式 f''(r)=0 赋予牛顿法意外三阶收敛（有效效率指数 3^(1/2)=1.732 vs Halley 1.442）；高曲率指数根 3/3 显著胜出（-3.40 vs -2.09/-0.58/-1.92），奇次多项式 1/3，0/12 截断，结论为「有条件成立」。

## 权威参考（≥3）

- [T. R. Scavo & J. B. Thoo, On the Geometry of Halley's Method (Amer. Math. Monthly, 1995)](https://www.tandfonline.com/doi/abs/10.1080/00029890.1995.12004594)
- [D. E. Muller, A Method for Solving Algebraic Equations Using an Automatic Computer (MTAC, 1956)](https://www.ams.org/journals/mcom/1956-10-056/S0025-5718-1956-0083822-0/)
- [A. M. Ostrowski, Solution of Equations in Euclidean and Banach Spaces (Academic Press, 1973)](https://en.wikipedia.org/wiki/Halley%27s_method)
