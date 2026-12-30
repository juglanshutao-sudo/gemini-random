# SPD 线性方程组求解器（Jacobi/GS/SOR/CG）12 种子对照实验室

- **项目编号**: `jacobi-gs-sor-cg-linear-solver-lab--gem36e3--p11`（批次 `20261231-gem-36e3` / 槽位 `P11`）
- **分类**: D — 探索研发与对照基准实验室
- **入口文件**: `experiment.py`
- **独立评审数**: 3
- **官方结论**: **已否证**

## 概述

12 种子配对实验表明，经 0.65×非对角行和移位后的近对角优势 SPD 矩阵（实际均值 cond(A)≈1.85）上，Gauss-Seidel 迭代数（6.42）显著少于 CG（8.00, t=+10.652），SOR(1.35) 过松弛至 14.92。官方结论：已否证。

## V3 修订与复验

3 名独立评审确认统计无误并诚实指出对角移位压缩了实际条件数且 omega=1.35 过松弛；V3 已修正图表误差棒遮挡、壁钟 3 位小数与 cond(A) 透明度说明，维持已否证结论。

## 权威参照

- [Saad, Y. (2003) — Iterative Methods for Sparse Linear Systems, SIAM](https://www-users.cse.umn.edu/~saad/IterMethBook_2ndEd.pdf)
- [Shewchuk, J. R. (1994) — An Introduction to the Conjugate Gradient Method](https://www.cs.cmu.edu/~quake-papers/painless-conjugate-gradient.pdf)
- [Wikipedia — Successive over-relaxation](https://en.wikipedia.org/wiki/Successive_over-relaxation)
