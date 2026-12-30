# P15 · Exploratory Lab: 1D Root-Finding Efficiency & Robustness (Bisection vs Newton vs Secant vs Brent)

- **Project ID**: `brent-vs-newton-rootfinding-lab--gem12e7--p15`
- **Batch**: `20261230-gem-12e7` | **Category**: `E (探索研发与对照实验)` | **Status**: `已完成 (V3)`
- **Entrypoint**: `rootfinding_lab.py` | **Independent Reviews**: `3`
- **Exploratory Verdict**: **`部分成立`**

## Overview
12-seed root-finding benchmark comparing Bisection, Newton-Raphson (endpoint x0=a and midpoint diagnostic x0=mid), Secant, and Brent's Method under uniform |f(x)| <= 1e-12 residual stopping across smooth convex and steep-sigmoid flat-tail regimes.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 176 prior projects; registered on `lab/coordination`.
- **V1**: Implemented `rootfinding_lab.py` and passed automated self-tests / baseline verification.
- **V2**: Completed 3 independent read-only subagent review(s).
- **V3**: Enforced uniform |f(x)| <= 1e-12 stopping across all solvers, guarded fb-fa==0 division in solve_brent, logged both total evaluations (f+df) and iterations, and added Newton_Midpoint diagnostic arm.

## Exploratory Findings & Official Verdict
- **Official Verdict**: **`部分成立`**
- **Summary**: H1 部分成立：光滑凸函数上 Brent 较二分法减少 78.39% 求值（9.33 vs 43.17，≥ 75% 达标），但按 f+df 1:1 计费时端点牛顿法仅减少 59.86%（17.33 次，未达 75%）；H2 成立：陡峭 Sigmoid 平坦尾部上端点牛顿法 100% 发散（中点牛顿诊断臂亦仅 33.3% 成功），而 Brent 100% 收敛且均值仅 10.67 次求值（较二分法降 75.57%）。3 名独立评审一致裁定「部分成立」。
- **Artifacts**: `results.json`, `benchmark_plot.png` (visually inspected).

## Authoritative References
- [Brent (1973) Algorithms for Minimization without Derivatives — Prentice-Hall](https://maths-people.anu.edu.au/~brent/pub/pub011.html)
- [SciPy Official Reference — scipy.optimize.brentq](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.brentq.html)
- [Press et al. (2007) Numerical Recipes, 3rd Edition — Chapter 9: Root Finding](http://numerical.recipes/)
