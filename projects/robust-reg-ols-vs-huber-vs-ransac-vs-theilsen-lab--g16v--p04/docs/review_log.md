# Review & Remediation Log — P04 (robust-reg-ols-vs-huber-vs-ransac-vs-theilsen-lab--g16v--p04)

- **Batch**: `20261230-g16v`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 消除 P0 超参泄漏：移除硬编码 resid_thresh=1.2 (3σ)，在 RANSAC 内实现 50% 崩溃点 LMedS 第一阶段纯数据驱动尺度估计，使其无需先验 σ 即可抵御 30% 高杠杆污染。
- 修复 P0 数值缺陷：fit_theil_sen 对 d=1 全同 x 改为返回有限零斜率+中位截距而非 NaN，并用标准化条件数 cond(Xs)>1e8 替代尺度敏感行列式过滤，增补 n<d+1 保护。
- 扩展至 20 种子，补齐 0%→40% 高杠杆崩溃曲线面板并将耗时面板改为对数 Y 轴消除底部裁剪，经 view_file 实图复验。

## Post-Remediation Verification

单线程 20 种子（n=240, d=3）实测：Gaussian Clean 下严格满足高斯-马尔可夫最优排序（OLS 0.0093 < Huber 0.0101 < LMedS-RANSAC 0.0103 < Theil-Sen 0.0212）；25% Y-Outliers 下 Huber（0.0201）与 LMedS-RANSAC（0.0146）相对 OLS（0.3019）降误 15–21×；20% Bad Leverage 下 OLS（0.7649）与 Huber（0.7708）均在 5% 污染即彻底崩溃，Theil-Sen 退化至 0.2099，唯有纯数据驱动 LMedS-RANSAC 保持 0.0115（直至 30% 仍 <0.02，35% 升至 0.3974）；耗时上 OLS（0.035 ms）< Huber（0.43 ms）<< RANSAC/Theil-Sen（13.1–14.1 ms）。
