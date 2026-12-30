# Hestenes-Stiefel vs Fletcher-Reeves、Dai-Yuan 与梯度下降非线性 CG 探索实验

- **项目编号**：`hestenes-stiefel-vs-fletcher-reeves-cg-lab--gem47s8--p13`（Batch `20261231-gem-47s8` · P13）
- **类别**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立子智能体只读评审（V2 → V3 闭环修复）
- **官方实验结论**：`有条件成立`

## 项目简介

在严格等梯度评估预算（180 次 f_and_g 调用，Strong Wolfe zoom 线搜索，d=16，12 种子，0/12 截断）下于四次强凸与耦合弯曲山谷目标对比 HS+、FR、DY 与最速下降。

## V3 迭代与评审修复

V3 按 3 名独立评审改为严格 180 次等梯度评估预算并替换为标准 Strong Wolfe zoom 线搜索；HS+ 在耦合山谷显著击败全部基线 (t<=-4.47)，在四次强凸上与 DY 统计打平 (t=+0.64)，官方结论：有条件成立。

## 权威参照

- [W. W. Hager & H. Zhang, A Survey of Nonlinear Conjugate Gradient Methods (Pacific J. Optim., 2006)](https://people.clas.ufl.edu/hager/files/cg-survey.pdf)
- [J. Nocedal & S. J. Wright, Numerical Optimization (2nd Ed., Chapter 5)](https://link.springer.com/book/10.1007/978-0-387-40065-5)
- [Y. H. Dai & Y. Yuan, A Nonlinear Conjugate Gradient Method with a Strong Global Convergence Property (SIAM J. Optim., 1999)](https://epubs.siam.org/doi/10.1137/S1052623497318992)
