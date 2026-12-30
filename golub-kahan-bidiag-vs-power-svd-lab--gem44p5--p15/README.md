# Golub-Kahan 双对角化 vs Randomized SVD、子空间迭代与幂迭代（16 次矩阵向量乘）探索实验

- **项目编号**：`golub-kahan-bidiag-vs-power-svd-lab--gem44p5--p15`（Batch `20261231-gem-44p5` / `P15`）
- **分类**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审数：3）

## 项目简介

在精确 16 次矩阵向量乘（8 次 A + 8 次 Aᵀ）同预算下，对比全再正交化 Golub-Kahan 双对角化、Randomized SVD、子空间迭代与幂迭代在谱聚集与几何衰减两类矩阵上的主奇异值估计误差。

## 探索实验官方结论

- **官方结论标签**：`成立`（`SUPPORTED`）
- **统计依据**：Under exact 16-matvec parity (8 A + 8 A^T), Golub-Kahan bidiagonalization wins 3/3 baselines on clustered-spectrum matrices and 3/3 on geometric-decay matrices.
- **产物文件**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 3 份独立子智能体严格评审。
- **V3**：V3 按 3 名独立评审意见将几何衰减区间衰减比调整至 r∈[0.84, 0.90] 彻底消除全部 4/12 下界截断（全表 8 格均 0/12 截断），并如实标注全再正交化 O(k²(m+n)) 额外内积开销；谱聚集（-7.34 vs -2.27/-2.55/-2.09）与几何衰减（-7.01 vs -2.01/-2.49/-2.62）双区间均 3/3 显著胜出，结论为「成立」。

## 权威参考（≥3）

- [G. H. Golub & W. Kahan, Calculating the Singular Values and Pseudo-Inverse of a Matrix (SIAM J. Numer. Anal., 1965)](https://epubs.siam.org/doi/10.1137/0702016)
- [N. Halko, P. G. Martinsson & J. A. Tropp, Finding Structure with Randomness (SIAM Review, 2011)](https://arxiv.org/abs/0909.4061)
- [G. H. Golub & C. F. Van Loan, Matrix Computations (4th ed., Johns Hopkins University Press, 2013)](https://www.press.jhu.edu/books/title/10678/matrix-computations)
