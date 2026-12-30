# 单变量多步时序预测（Naive / SES / Holt / Ridge-AR4）趋势与平稳 AR 12 种子实证研究

- **项目 ID**：`forecast-naive-ses-holt-ar2-lab--gem29d6--p12`
- **所属批次**：`20261230-gem-29d6`（槽位 `P12`）
- **类别**：`E` — 探索性多基线 12 种子科学实验研究
- **状态**：已完成（V3，独立评审数：3）
- **入口文件**：`experiment.py`

## 简介

探索性 12 种子（2901–2912）单变量 12 步滚动时序预测基准（零测试集泄露），在线性趋势与平稳振荡 AR(2) 两类机制下系统对比 Naive、SES、Holt 双指数平滑与 L2 正则化 Ridge-AR(4) 的多步 RMSE 表现。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **复现图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 3 名独立只读评审员代码与方法学审计。
- **V3**：3 名独立评审一致 PASS，V3 优化图表标签间距并复验。线性趋势上 Holt RMSE 0.6799 较 Naive (2.7161) 降 74.97% 并优于 SES 3.3306（H1 成立）；平稳 AR(2) 上 Ridge-AR4 1.2261 显著优于 Holt 2.0553（H2 成立）；Holt 未能在两类机制同时胜出（H3 否证），诚实结论：部分成立。

## 快速运行与复现

```bash
python3 experiment.py --self-test && python3 experiment.py
```

## 权威参照（≥ 3 个）

- [Hyndman, R. J. & Athanasopoulos, G. (2021). Forecasting: Principles and Practice (3rd ed.). OTexts.](https://otexts.com/fpp3/)
- [Holt, C. C. (2004). Forecasting seasonals and trends by exponentially weighted moving averages. IJF, 20(1).](https://doi.org/10.1016/j.ijforecast.2003.09.015)
- [Box, G. E. P. et al. (2015). Time Series Analysis: Forecasting and Control (5th ed.). Wiley.](https://onlinelibrary.wiley.com/doi/book/10.1002/9781118619193)
