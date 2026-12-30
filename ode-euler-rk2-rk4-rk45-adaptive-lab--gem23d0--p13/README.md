# 常微分方程数值积分：Euler vs RK2 vs RK4 vs 自适应 RK45 实验室 (`P13`)

- **批次**：`20261230-gem-23d0` · **类别**：`E` (探索研发与算法实证实验) · **入口**：`experiment.py`
- **独立评审数**：3 · **状态**：已完成 (`V3`)
- **官方结论**：`部分成立`

## 简介

12 种子对比定步长 Euler/RK2/RK4 与 Dormand-Prince 5(4) 自适应 RK45（含 FSAL）。等 400 次 RHS 求值下 RK4 误差 5.20e-5 优于 RK2 252.2×、优于 Euler 6073.5×（未达 10⁴×，H1 否证）；Van der Pol μ≈5 上 RK45 求值数减少 2.236×（909.5 vs 2033.3，H2 成立）；光滑振子上定步长 RK4 耗时快 2.128×（H3 成立）；官方结论：部分成立。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：3 名独立评审全票 PASS：评审 #3 用精确分数 Fraction 校验 Dormand-Prince 5(4) Butcher 表、FSAL 及 5 阶/4 阶条件全精确，实测收敛阶 1.01/2.02/4.02，图表清晰。
- **V3 修复与复验**：维持三审全票通过的数值实现与诚实结论「部分成立」，完成元数据与目录归档。

## 权威参照

- [J. R. Dormand & P. J. Prince (1980) — A family of embedded Runge-Kutta formulae (J. Comput. Appl. Math.)](https://www.sciencedirect.com/science/article/pii/0771050X80900133)
- [E. Hairer, S. P. Nørsett & G. Wanner (1993) — Solving Ordinary Differential Equations I](https://link.springer.com/book/10.1007/978-3-540-78862-1)
- [SciPy Official Docs — scipy.integrate.RK45](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.RK45.html)
