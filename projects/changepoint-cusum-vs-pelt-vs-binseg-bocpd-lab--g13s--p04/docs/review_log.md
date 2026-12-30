# Review & Remediation Log — P04 (changepoint-cusum-vs-pelt-vs-binseg-bocpd-lab--g13s--p04)

- **Batch**: `20261230-g13s`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 修复在线 CUSUM 数据泄露：移除全局均值/标准差预标准化，改用严格因果在线递推基线估计与因果后变点评估窗口。
- 将 PELT/BinSeg 区间高斯似然代价改为中心化前缀和实现，消除大常数偏移（如 +1e6）时的灾难性相消误差。
- 用 scipy.special.gammaln 替换纯 Python math.lgamma 循环加速 BOCPD >2.3x，新增 0-CP 平稳误报对照组并修正图表运行耗时标题，经 view_file 视觉复验通过。

## Post-Remediation Verification

10 种子（T=320, 容差窗口 14, 严格因果在线评估）实测：均值突变上 PELT（F1=1.000, 8.901ms）、BinSeg（F1=1.000, 1.294ms）与 BOCPD（F1=1.000, 延迟 0.33 步, 14.206ms，较 V1 提速 >2.3x）表现最优，流式 CUSUM F1=0.8571（0.155ms）；方差突变上 PELT 保持 F1=1.000（10.968ms），BinSeg 0.9286，BOCPD 0.800（Precision=1.0），而一阶均值 CUSUM 降至 0.400；零变点平稳对照组（null_stationary）中 PELT/BinSeg 均仅 0.10 次误报/序列，在线 CUSUM/BOCPD 分别为 0.60 与 0.80 次/序列。
