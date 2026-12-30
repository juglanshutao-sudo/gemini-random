# Golub-Kahan LSQR vs CGLS、正规方程与梯度下降病态最小二乘探索实验

- **项目编号**：`lsqr-vs-cgls-normal-eq-illcond-lab--gem48t9--p12`（Batch 48 / `20261231-gem-48t9` / `P12`）
- **类别**：D. 探索性科学计算与算法假设检验
- **入口文件**：`experiment.py`
- **探索研发**：是 | **真实需求证据**：否 | **独立评审数**：3
- **官方实验结论**：`部分成立`

## 项目简介

12 种子病态最小二乘对照实验（m=120, n=36, 120 次迭代）：中等条件数下 LSQR（-13.73，逼近 SVD 真值 -13.80）显著胜过 CGLS、直接正规方程与 BB-GD；极端病态 κ~3e8 下正规方程 Cholesky 7/12 失败，LSQR 显著胜过 CGLS 与 BB-GD 且略优于正规方程（未达显著）。

## V0—V3 迭代与评审修复记录

- **V0**：检索历史 752 项作品目录确认零主题重叠，在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型与对应验证脚本/12 种子对照实验。
- **V2**：接受 3 名独立只读评审员审计。
- **V3**：采纳 3 名独立评审意见：统一 120 Av + 121 A^T u 矩阵向量乘计数、记录 Cholesky 回退次数与 SVD 基准，将 Regime B 调至 κ~3e8 以真实检验 κ² 崩溃，0/12 截断，官方结论：部分成立。

## 真实权威参照

- [Paige & Saunders, LSQR: An Algorithm for Sparse Linear Equations and Sparse Least Squares (ACM TOMS, 1982)](https://dl.acm.org/doi/10.1145/355984.355989)
- [Golub & Van Loan, Matrix Computations (4th ed.)](https://jhupbooks.press.jhu.edu/title/matrix-computations)
- [Björck, Numerical Methods for Least Squares Problems (SIAM)](https://epubs.siam.org/doi/book/10.1137/1.9781611971484)
