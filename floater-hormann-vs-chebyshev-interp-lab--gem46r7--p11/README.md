# Floater-Hormann 有理重心插值 vs Chebyshev 与等距多项式探索实验

- **项目编号**：`floater-hormann-vs-chebyshev-interp-lab--gem46r7--p11`（批次 `20261231-gem-46r7` · 槽位 `P11`）
- **分类**：D · 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **状态**：已完成（V0–V3，独立评审 3 份）
- **入口文件**：`experiment.py`
- **官方实验结论**：**`有条件成立`**

## 项目概述

在 N=25 节点预算下，通过 12 种子在全区间 [-1,1]（1001 点）对比 Floater-Hormann (d=4) 与 Chebyshev 重心插值、三次样条及等距多项式（0/12 截断）。

## V3 独立评审修复记录

V3 扩展评估网格至全区间 [-1,1]（1001 点）并显式记录中心节点密度与渐近收敛边界；结论：有条件成立（runge_equispaced 3/3, rough_kinked 2/3）。

## 权威参照（References）

- [M. S. Floater & K. Hormann, Barycentric Rational Interpolation with No Poles and High Rates of Approximation (Numer. Math., 2007)](https://link.springer.com/article/10.1007/s00211-007-0093-y)
- [J.-P. Berrut & L. N. Trefethen, Barycentric Lagrange Interpolation (SIAM Review, 2004)](https://epubs.siam.org/doi/10.1137/S0036144502417715)
- [L. N. Trefethen, Approximation Theory and Approximation Practice (SIAM)](https://people.maths.ox.ac.uk/trefethen/ATAP/)
