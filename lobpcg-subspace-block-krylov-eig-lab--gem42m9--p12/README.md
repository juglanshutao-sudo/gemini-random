# LOBPCG vs Block Krylov / 子空间迭代 / 收缩幂法精确矩阵乘预算特征值实验室

- **项目编号**：`lobpcg-subspace-block-krylov-eig-lab--gem42m9--p12`（批次 `20261231-gem-42m9` / 槽位 `P12`）
- **分类**：`D` — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方科学结论**：`部分成立`

## 项目简介

通过 MatvecCounter 严格强制单列矩阵乘预算对齐（聚集谱 72 列、间隙谱 28 列，0/12 地板截断）：缓存版 LOBPCG 在两类谱上均显著优于子空间迭代 (t=-17.9149/-31.0062) 与收缩幂法 (t=-19.9999/-18.9473)，但略逊于全基缓存的 Block Krylov (t=6.1574/5.0202)。官方结论：部分成立。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 3 名独立只读子智能体评审。
- **V3**：根据三名评审一致指出的 CRITICAL 矩阵乘预算不均问题，重构 LOBPCG（缓存 AX/AP）与 Block Krylov（缓存 AQ），用 MatvecCounter 强制四法单列矩阵乘数完全一致，并调低间隙谱预算彻底消除地板截断（0/12）。

## 实验结果图表

![Benchmark Plot](benchmark_plot.png)


## 权威参考资料

- [Knyazev, A. V. (2001) — Toward the Optimal Preconditioned Eigensolver: LOBPCG, SIAM J. Sci. Comput.](https://epubs.siam.org/doi/10.1137/S1064827500366124)
- [Musco & Musco (2015) — Randomized Block Krylov Methods for Stronger and Faster Approximate SVD, NeurIPS](https://arxiv.org/abs/1504.05477)
- [Saad, Y. (2011) — Numerical Methods for Large Eigenvalue Problems](https://www-users.cse.umn.edu/~saad/eig_book_2ndEd.pdf)
