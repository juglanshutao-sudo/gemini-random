# Brent 混合求根法 vs 二分/割线/Newton-Raphson 多态函数探索评测

- **项目编号**：`brent-method-vs-bisection-secant-newton-root-lab--gem81d6--p12`
- **所属批次**：`20270101-gem-81d6`（槽位 `P12`，类别 `D`）
- **主入口**：`experiment.py / results.json / benchmark_plot.png`
- **独立评审数**：3
- **状态**：已完成

## 项目简介

12 种子可复现一维非线性求根对照实验，官方结论「成立」：在光滑单峰（A: Brent 9.33 次且 12/12 收敛 vs Bisection 38.5 / Secant 12.33 / Newton 17.0）、高次扁平根（B: Brent 18.17 vs 26.33 / 18.42 / 30.83）及陡峭拐点非单调函数（C: Brent 10.42 次 12/12 收敛 vs Bisection 40.17 / Secant 101.33 仅 2/12 收敛 / Newton 120.0 0/12 全部发散）中，Brent 兼具 100% 括号收敛保证与显著最少的平均函数求值次数。

## 探索假设与失败判据

- **可证伪假设**：假设 H1–H3：在光滑函数、扁平多阶根及含拐点易发散三类负载（12 种子）上，Brent 混合求根法在保持与二分法相同的 100% 括号收敛可靠性的同时，平均函数求值次数显著低于二分法，且在病态拐点负载（Regime C）上避免 Secant 与 Newton-Raphson 的发散失效。
- **失败判据**：若 Brent 在任一负载收敛率低于 100%，或在 12 种子配对 t 检验（df=11, t_crit=2.201）中未能显著少于 Bisection 求值次数，则结论降级或否证。
- **官方结论**：**成立**
- **基准图表**：![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：完成核心功能、规则集或 12 种子基准实验实现与首轮自测。
- **V2**：完成 3 名独立评审员代码与实验审查。
- **V3**：三名独立评审（Reviewer-A/B/C）全部给出 PASS：Brent 反二次插值+二分回退实现严格遵循 Brent (1973)，12 种子配对检验与 36/36 全收敛记录完整，图表清晰无重叠。

## 权威参考资料

- [Brent (1973) — Algorithms for Minimization without Derivatives (Prentice-Hall)](https://maths-people.anu.edu.au/~brent/pub/pub011.html)
- [SciPy Reference — scipy.optimize.brentq](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.brentq.html)
- [Press et al. — Numerical Recipes: Root Finding and Nonlinear Sets of Equations](https://numerical.recipes/)
