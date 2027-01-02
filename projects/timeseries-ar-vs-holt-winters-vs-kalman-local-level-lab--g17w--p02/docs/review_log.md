# Review & Remediation Log — P02 (timeseries-ar-vs-holt-winters-vs-kalman-local-level-lab--g17w--p02)

- **Batch**: `20261230-g17w`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 将 V1 单一训练/测试切分升级为 5 起点 × 12 种子 = 60 折真滚动窗口（Rolling-Origin）评估。
- 修复 Holt-Winters 初始季节分量重复计入与未去趋势问题，并将 Kalman 滤波协方差更新改为 Joseph 形式保证正定对称。
- 移除分类工况间的误导性折线，改用分组散点 + IQR 误差棒 + MASE=1.0 基准虚线，经 view_file 实图复验清晰无重叠。

## Post-Remediation Verification

60 折单线程实测：Linear Trend 下 AR(12) OLS（MASE=0.197, 0.074 ms）与调参 Holt-Winters（0.204, 1.066 ms）最优；Additive Seasonal 下 Holt-Winters（0.479）领先 AR(12)（0.550），无季节项的 Kalman 退化至 9.513；AR(2) Damped 下 AR(12) 独占鳌头（0.657 vs HW 1.396）；Level-Shift Break 下 Seasonal Naive（0.459）因无历史惯性滞后表现最稳健，显著优于 AR(12)（0.734）与 Holt-Winters（0.805）。
