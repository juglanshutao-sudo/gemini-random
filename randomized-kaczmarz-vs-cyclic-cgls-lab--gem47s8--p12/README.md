# Randomized Kaczmarz vs Cyclic Kaczmarz、CGLS 与梯度下降探索实验

- **项目编号**：`randomized-kaczmarz-vs-cyclic-cgls-lab--gem47s8--p12`（Batch `20261231-gem-47s8` · P12）
- **类别**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立子智能体只读评审（V2 → V3 闭环修复）
- **官方实验结论**：`已否证`

## 项目简介

在等行访问工作量（16 epochs，m=140, n=24，12 种子，0/12 截断）下对比 Strohmer-Vershynin 随机 Kaczmarz 与循环 Kaczmarz、行归一化 CGLS、原始 CGLS 与批量 GD。

## V3 迭代与评审修复

V3 按 3 名独立评审解耦病态与异质缩放体制、补充行归一化 CGLS 基线并分离 RNG 流；RK 虽击败 CGLS/GD 但两体制均显著输给无放回循环 Kaczmarz (t=+17.66/+5.52)，官方结论诚实判定：已否证。

## 权威参照

- [T. Strohmer & R. Vershynin, A Randomized Kaczmarz Algorithm with Exponential Convergence (J. Fourier Anal. Appl., 2009)](https://link.springer.com/article/10.1007/s00041-008-9030-4)
- [D. Needell, Randomized Kaczmarz Solver for Noisy Linear Systems (BIT Numer. Math., 2010)](https://link.springer.com/article/10.1007/s10543-010-0265-5)
- [A. Björck, Numerical Methods for Least Squares Problems (SIAM)](https://epubs.siam.org/doi/book/10.1137/1.9781611971484)
