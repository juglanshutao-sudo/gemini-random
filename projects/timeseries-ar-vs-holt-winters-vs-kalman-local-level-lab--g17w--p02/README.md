# 时间序列预测模型严格滚动窗口对比实验室 (AR(12) OLS vs Holt-Winters vs Kalman Local-Trend)

- **批次 / 槽位**: `20261230-g17w` / `P02`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

在严格零泄漏滚动多步预测协议（5 个预测起点 × 12 种子 = 60 折，H=24, P=12）下，跨线性趋势、加性季节性、阻尼 AR(2) 与阶跃突变 4 类工况，定量对比 Seasonal Naive、AR(12) OLS、验证集调参的加性 Holt-Winters 与 Joseph 稳定型局部线性趋势 Kalman 状态空间模型的 MASE、sMAPE 与单线程耗时。

## 核心机制

采用严格历史切片滚动评估杜绝未来信息泄漏；对 Holt-Winters 实行去趋势初始化与训练集内网格调参，并将 Kalman 协方差更新升级为正定保对称的 Joseph 形式。

## V2–V3 实测结果与验收结论

60 折单线程实测：Linear Trend 下 AR(12) OLS（MASE=0.197, 0.074 ms）与调参 Holt-Winters（0.204, 1.066 ms）最优；Additive Seasonal 下 Holt-Winters（0.479）领先 AR(12)（0.550），无季节项的 Kalman 退化至 9.513；AR(2) Damped 下 AR(12) 独占鳌头（0.657 vs HW 1.396）；Level-Shift Break 下 Seasonal Naive（0.459）因无历史惯性滞后表现最稳健，显著优于 AR(12)（0.734）与 Holt-Winters（0.805）。

## V2 独立对抗评审整改摘要

- 将 V1 单一训练/测试切分升级为 5 起点 × 12 种子 = 60 折真滚动窗口（Rolling-Origin）评估。
- 修复 Holt-Winters 初始季节分量重复计入与未去趋势问题，并将 Kalman 滤波协方差更新改为 Joseph 形式保证正定对称。
- 移除分类工况间的误导性折线，改用分组散点 + IQR 误差棒 + MASE=1.0 基准虚线，经 view_file 实图复验清晰无重叠。

## 参考项目与文献

- https://pubsonline.informs.org/doi/10.1287/mnsc.6.3.324
- https://otexts.com/fpp3/
- https://academic.oup.com/book/16563
- https://www.statsmodels.org/stable/generated/statsmodels.tsa.statespace.exponential_smoothing.ExponentialSmoothing.fit.html
- https://www.statsmodels.org/devel/generated/statsmodels.tsa.statespace.structural.UnobservedComponents.html
