# 鲁棒线性回归抗离群与崩溃点实验室 (OLS vs Huber IRLS vs LMedS-RANSAC vs Theil-Sen)

- **批次 / 槽位**: `20261230-g16v` / `P04`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

在纯高斯无污染、25% 垂直 Y-离群值、20% 高杠杆污染（Bad Leverage）与柯西重尾噪声 4 类工况以及 0%→40% 高杠杆污染崩溃曲线（Breakdown Curve）上，系统对比 OLS、Huber IRLS、全数据驱动两阶段 LMedS-RANSAC 与尺度无关条件数保护 Theil-Sen 的斜率误差与单线程耗时。

## 核心机制

彻底移除 RANSAC 的先验 σ 泄漏阈值，改用 50% 崩溃点的 Rousseeuw LMedS 第一阶段最小中位数残差自动估计噪声尺度；将 Theil-Sen 奇异子集过滤从尺度敏感行列式升级为标准化条件数 cond(Xs)>1e8，并修复 d=1 全同 x 返回 NaN 的 P0 缺陷。

## V2–V3 实测结果与验收结论

单线程 20 种子（n=240, d=3）实测：Gaussian Clean 下严格满足高斯-马尔可夫最优排序（OLS 0.0093 < Huber 0.0101 < LMedS-RANSAC 0.0103 < Theil-Sen 0.0212）；25% Y-Outliers 下 Huber（0.0201）与 LMedS-RANSAC（0.0146）相对 OLS（0.3019）降误 15–21×；20% Bad Leverage 下 OLS（0.7649）与 Huber（0.7708）均在 5% 污染即彻底崩溃，Theil-Sen 退化至 0.2099，唯有纯数据驱动 LMedS-RANSAC 保持 0.0115（直至 30% 仍 <0.02，35% 升至 0.3974）；耗时上 OLS（0.035 ms）< Huber（0.43 ms）<< RANSAC/Theil-Sen（13.1–14.1 ms）。

## V2 独立对抗评审整改摘要

- 消除 P0 超参泄漏：移除硬编码 resid_thresh=1.2 (3σ)，在 RANSAC 内实现 50% 崩溃点 LMedS 第一阶段纯数据驱动尺度估计，使其无需先验 σ 即可抵御 30% 高杠杆污染。
- 修复 P0 数值缺陷：fit_theil_sen 对 d=1 全同 x 改为返回有限零斜率+中位截距而非 NaN，并用标准化条件数 cond(Xs)>1e8 替代尺度敏感行列式过滤，增补 n<d+1 保护。
- 扩展至 20 种子，补齐 0%→40% 高杠杆崩溃曲线面板并将耗时面板改为对数 Y 轴消除底部裁剪，经 view_file 实图复验。

## 参考项目与文献

- https://projecteuclid.org/journals/annals-of-mathematical-statistics/volume-35/issue-1/Robust-Estimation-of-a-Location-Parameter/10.1214/aoms/1177703732.full
- https://www.cs.ait.ac.th/~mdailey/cvreadings/Fischler-RANSAC.pdf
- https://www.tandfonline.com/doi/abs/10.1080/01621459.1968.10480934
- https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.HuberRegressor.html
- https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.RANSACRegressor.html
- https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.TheilSenRegressor.html
