# Cyclic Jacobi vs Wilkinson-Shifted QR、无移位 QR 与幂迭代对称特征值探索实验

- **项目编号**：`jacobi-eigen-vs-qr-shift-symmetric-lab--gem47s8--p15`（Batch `20261231-gem-47s8` · P15）
- **类别**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立子智能体只读评审（V2 → V3 闭环修复）
- **官方实验结论**：`部分成立`

## 项目简介

在 n=14 实对称矩阵（12 种子，分离谱与聚集谱双体制）对比 4 sweep Cyclic Jacobi 与 Householder 三对角化 Wilkinson QR、三对角无移位 QR 及降维幂迭代。

## V3 迭代与评审修复

V3 按 3 名独立评审重大重构：为 QR 基线补齐精确 Householder 三对角化并校准公平迭代预算（36 步）；Jacobi (-5.97/-4.11) 稳定击败无移位 QR 与幂迭代 (t<=-8.23)，但负于立方收敛的三对角 Wilkinson QR (-13.96/-13.94)，官方结论由假阳性重判为：部分成立。

## 权威参照

- [G. H. Golub & C. F. Van Loan, Matrix Computations (4th Ed., Chapter 8: Symmetric Eigenvalue Problems)](https://jhupbooks.press.jhu.edu/title/matrix-computations)
- [J. H. Wilkinson, Global Convergence of Tridiagonal QR Algorithm with Origin Shifts (Linear Algebra Appl., 1968)](https://www.sciencedirect.com/science/article/pii/0024379568900177)
- [J. Demmel & K. Veselić, Jacobi's Method is More Accurate than QR (SIAM J. Matrix Anal. Appl., 1992)](https://epubs.siam.org/doi/10.1137/0613074)
