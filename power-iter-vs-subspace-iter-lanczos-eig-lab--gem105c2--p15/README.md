# Lanczos 三对角化 vs 幂迭代 / 块子空间迭代（k=4）12 种子主特征值收敛探索实验

- **项目编号**: `power-iter-vs-subspace-iter-lanczos-eig-lab--gem105c2--p15`
- **批次**: `20270102-gem-105c2`（槽位 `P15`）
- **分类**: D · 探索研发与对照实验
- **入口文件**: `experiment.py`
- **当前阶段**: V3（已完成，独立评审 3 名）

## 项目简介

12 种子 n=120 随机对称正定矩阵主特征值收敛实验（相对误差 <1e-8，上限 400 次矩阵-向量乘）：宽谱隙（1.35x）下 Lanczos 均值 12.17 次 matvec（较幂迭代 35.17 减少 65.40%，t=20.15）；窄谱隙（1.02x）下 Lanczos 12/12 收敛仅需 33.67 次（较幂迭代 367.25、10/12 收敛减少 90.83%，t=35.60；块子空间 k=4 在 400 上限处右删失 0/12 收敛）。官方结论：成立。

## 探索实验官方结论

- 官方结论标签：**成立**
- 独立评审数量：**3 名**（Reviewer-A / Reviewer-B / Reviewer-C）
- 实验结果图表：`benchmark_plot.png` 与 `results.json`

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 独立评审 A PASS、独立评审 B/C（NEEDS_FIX）：指出 tight_gap 下 subspace_k4 在 max_matvecs=400 处右删失（0/12 收敛）且 power 仅 10/12 收敛，需在结果与图表中显式标出 400 上限虚线、各方法收敛计数、per_seed 原始数组及 k=4 块迭代/全重正交化开销说明。
4. **V3**: results.json 补充 per_seed、converged_out_of_12 与方法论口径说明，改用未舍入均值计算降幅；图表绘制 400 matvecs 红色虚线上限并清晰标注每根柱体的均值与收敛计数（避免与误差棒重叠），视觉复核通过。

## 权威参照（≥ 3 项）

- [Lanczos, C. (1950) — An Iteration Method for the Solution of the Eigenvalue Problem (J. Res. NBS)](https://doi.org/10.6028/jres.045.026)
- [Golub, G. H. & Van Loan, C. F. — Matrix Computations (Chapter 10: Large Symmetric Eigenvalue Problems)](https://www.press.jhu.edu/books/title/10678/matrix-computations)
- [Saad, Y. (2011) — Numerical Methods for Large Eigenvalue Problems (SIAM Classics)](https://doi.org/10.1137/1.9781611970739)
