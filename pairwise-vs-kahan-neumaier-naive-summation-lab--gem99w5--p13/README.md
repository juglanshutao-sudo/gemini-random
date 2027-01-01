# Pairwise vs Kahan, Neumaier & Naive 浮点求和精度 12 种子对照实验

- **项目 ID**：`pairwise-vs-kahan-neumaier-naive-summation-lab--gem99w5--p13`
- **批次 / 槽位**：`20270102-gem-99w5` / `P13`
- **类别**：D（探索研发与对照实验）
- **入口文件**：`experiment.py`
- **配额属性**：探索研发=是 · 真实需求证据=否 · 独立评审=3 人次
- **官方结论**：`有条件成立`
- **当前状态**：`已完成 (V3)`

## 简介

12 种子（9901–9912，n=4096）IEEE 754 浮点求和对照实验：均匀正数下 Pairwise 较 Naive 降低 6.2 个数量级误差（log10 err -17.45 vs -11.24）；但在 ±1e16 尖峰加微尾工况下 Pairwise（err=4.1）与 Kahan（err=0.6）均严重失真，仅 Neumaier 维持近机器精度（8.72e-13）。官方结论：有条件成立。

## V3 评审修复与验证记录

应用三名独立评审（Reviewer-A/B/C）修复：将 Neumaier 误差描述严谨化为 `near machine precision`、条件化 verdict 判定，并在图表纵轴显式标注 `-18 = 0 floor`；12 种子复验并视觉验收重绘图表。

## 基准图表

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [Higham (1993): The Accuracy of Floating Point Summation (SIAM J. Sci. Comput.)](https://doi.org/10.1137/0914050)
- [Kahan (1965): Further Remarks on Reducing Truncation Errors (CACM)](https://doi.org/10.1145/363707.363723)
- [Neumaier (1974): Rundungsfehleranalyse einiger Verfahren zur Summation endlicher Summen (ZAMM)](https://doi.org/10.1002/zamm.19740540106)
