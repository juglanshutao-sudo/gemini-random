# Strang 二阶算子分裂 vs Lie-Trotter、显式 RK2 与 Crank-Nicolson（20 步）探索实验

- **项目编号**：`strang-vs-lie-trotter-splitting-ode-lab--gem45q6--p12`（Batch `20261231-gem-45q6` / `P12`）
- **分类**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在 20 步同预算下对比 Strang 二阶分裂、Lie-Trotter 一阶分裂、显式 RK2 与二阶 A-稳定 Crank-Nicolson 在非对易刚性与温和非刚性线性 ODE 上的 12 种子相对 L2 误差（0/12 截断）。

## 探索实验官方结论

- **官方结论标签**：`成立`（`SUPPORTED`）
- **统计依据**：At 20-step parity against strong 2nd-order baselines (including A-stable Crank-Nicolson), Strang splitting wins 3/3 baselines on non-commuting stiff ODEs and 3/3 on mild non-stiff ODEs (assuming exact sub-propagators).
- **产物文件**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 3 份独立子智能体严格评审。
- **V3**：V3 按 3 名独立评审意见将一阶隐式欧拉升级为强二阶 A-稳定 Crank-Nicolson 基线，并将刚性特征值收窄至 [-12, -2] 消除分母塌缩导致的相对误差畸变；在子传播子可廉价精确获取前提下，刚性（-2.62 vs -1.31/-1.53/-1.91，对 CN t=-3.69）与非刚性（-3.65 vs -2.06/-2.54/-2.86，对 CN t=-15.15）双区间均 3/3 显著胜出，0/12 截断，结论为「成立」。

## 权威参考（≥3）

- [G. Strang, On the Construction and Comparison of Difference Schemes (SIAM J. Numer. Anal., 1968)](https://epubs.siam.org/doi/10.1137/0705041)
- [R. I. McLachlan & G. R. W. Quispel, Splitting Methods (Acta Numerica, 2002)](https://www.cambridge.org/core/journals/acta-numerica/article/splitting-methods/)
- [E. Hairer, C. Lubich & G. Wanner, Geometric Numerical Integration (Springer, 2006)](https://link.springer.com/book/10.1007/3-540-30666-8)
