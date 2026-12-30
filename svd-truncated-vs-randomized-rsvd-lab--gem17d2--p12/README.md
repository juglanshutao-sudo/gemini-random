# 探索研发：截断 SVD vs 随机化 SVD（rSVD 幂迭代）低秩逼近基准实验室

- **项目 ID**：`svd-truncated-vs-randomized-rsvd-lab--gem17d2--p12`
- **批次**：`20261230-gem-17d2`（槽位 `P12`）
- **类别**：`E` — 探索性算法与基准研究
- **入口文件**：`rsvd_lab.py`
- **独立评审数**：3 名
- **官方实验结论**：`成立`

## 项目简介

12 种子可复现实验对比 Exact Truncated SVD、rSVD(q=2)、rSVD(q=0) 与列采样在快衰减与慢衰减（σ_i=i^-0.5）奇异值谱矩阵（300×200, k=12, p=8）上的 Frobenius 逼近误差与墙钟加速比。

## 基准实验图表

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：3 名独立评审一致建议「成立」（MINOR）：H1 与 H2 全部预注册指标高余量达标；建议在计时循环前增加 BLAS 预热以减少冷启动墙钟波动。
- **V3（修复复验）**：增加 BLAS 预热并重跑 12 种子复测：快衰减 rSVD(q=2) 超额误差 0.0%（≤1.0%）、加速比 8.05×（≥2.0×）；慢衰减 rSVD(q=0) 超额误差 16.03%（≥5.0%）、rSVD(q=2) 降至 0.22%（削减 98.62% ≥50%），视觉复核图表无误。

## 真实权威参照

- [Halko, Martinsson & Tropp (2011) — Finding Structure with Randomness: Probabilistic Algorithms for Constructing Approximate Matrix Decompositions (SIAM Review)](https://epubs.siam.org/doi/10.1137/090771806)
- [Golub & Van Loan (2013) — Matrix Computations (4th ed., Johns Hopkins Univ. Press)](https://jhupbooks.press.jhu.edu/title/matrix-computations)
- [scikit-learn randomized_svd Implementation Reference](https://scikit-learn.org/stable/modules/generated/sklearn.utils.extmath.randomized_svd.html)
