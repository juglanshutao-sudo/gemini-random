# Ridders 指数外推求根 vs Brent、Illinois 与二分法无导数求根探索实验

- **项目编号**：`ridders-vs-brent-secant-root-lab--gem46r7--p13`（批次 `20261231-gem-46r7` · 槽位 `P13`）
- **分类**：D · 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **状态**：已完成（V0–V3，独立评审 3 份）
- **入口文件**：`experiment.py`
- **官方实验结论**：**`有条件成立`**

## 项目概述

在精确 B=8 次函数求值同预算下，通过 12 种子对比 Ridders、Brent、Illinois 与二分法在陡峭指数根与温和多项式根上的收敛精度（0/12 截断）。

## V3 独立评审修复记录

V3 同步文档预算说明至 B=8、统一全部 4 种算法按最优 |f(x)| 返回 best_x 并补充中位数/IQR 统计；结论：有条件成立（steep_exp 3/3, mild_poly 2/3）。

## 权威参照（References）

- [C. J. F. Ridders, A New Algorithm for Computing a Single Root of a Real Continuous Function (IEEE Trans. CAS, 1979)](https://ieeexplore.ieee.org/document/1084546)
- [R. P. Brent, Algorithms for Minimization without Derivatives (Prentice-Hall, 1973)](https://maths-people.anu.edu.au/~brent/pub/pub011.html)
- [M. Dowell & P. Jarratt, A Modified Regula Falsi Method for Computing the Root of an Equation (BIT, 1971)](https://link.springer.com/article/10.1007/BF01934364)
