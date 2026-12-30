# 重度污染鲁棒线性回归（RANSAC/LMedS/Theil-Sen/Huber/OLS）12 种子对照实验室

- **项目编号**：`ransac-lmeds-theil-sen-ols-outlier-lab--gem40j7--p15`
- **批次 / 槽位**：`20261231-gem-40j7` / `P15`
- **类别**：`D`（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审人次**：3
- **官方结论**：`有条件成立`

## 项目简介

在 30% 对抗高杠杆离群点与 10% 轻度垂直离群点（N=120, 12 种子 4001..4012）上对比 RANSAC、无阈值 LMedS、Theil-Sen、Huber IRLS 与 OLS。30% 杠杆污染下 RANSAC（0.0352）与无阈值 LMedS（0.0349, t=+1.00）均以百倍优势碾压 Theil-Sen（4.236, t=-21.44）、Huber IRLS（3.693, t=-22.94）与 OLS（3.400, t=-30.67）；10% 轻度污染下仅显著优于 OLS（t=-3.93），与 LMedS/Huber/Theil-Sen 无显著差异。官方结论：有条件成立。

## 迭代记录（V0—V3）

- **V0**：完成零重叠核查与 `lab/coordination` 登记。
- **V1**：完成核心实现与自动化测试/基准实验。
- **V2**：完成 3 名独立只读评审员深度审查。
- **V3**：V2 独立评审检出 2 项关键缺陷：Huber IRLS 加权最小二乘漏取 sqrt(w) 及缺失 slug 中的 LMedS 估计器，且左图线性纵轴压扁 RANSAC 柱体；V3 全部修复（补齐无阈值 LMedS、修正 sqrt(w) 权重、左图改用 log10 纵轴），5 种方法全量复验与视觉复核通过。

## 权威参照

- [Fischler, M. A. & Bolles, R. C. (1981) — Random Sample Consensus (RANSAC), Comm. ACM 24(6)](https://dl.acm.org/doi/10.1145/358669.358692)
- [Rousseeuw, P. J. (1984) — Least Median of Squares Regression, JASA 79(388)](https://www.tandfonline.com/doi/abs/10.1080/01621459.1984.10477105)
- [Huber, P. J. & Ronchetti, E. M. (2009) — Robust Statistics (2nd ed.)](https://onlinelibrary.wiley.com/doi/book/10.1002/9780470434697)
