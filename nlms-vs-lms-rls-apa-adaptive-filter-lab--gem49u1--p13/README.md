# 归一化最小均方 NLMS vs 标准 LMS、递归最小二乘 RLS 与符号 LMS 自适应滤波探索实验

- **项目编号**：`nlms-vs-lms-rls-apa-adaptive-filter-lab--gem49u1--p13`（批次 `20261231-gem-49u1` · 槽位 `P13`）
- **类别**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3） · 独立评审数：3

## 简介
在 M=16 抽头 FIR 通道辨识（T=1500, 3 工况 × 12 种子，留出 3 种子 4898..4900 稳定性调参）上对比 NLMS、LMS、RLS 与 Sign-LMS。官方结论：部分成立（R2 有色 AR(1) 中 NLMS 优于 LMS 但劣于 RLS -33.7dB；R1 低功率尾段 LMS/RLS 占优；R3 脉冲噪声下 Sign-LMS 以 -30.3dB 显著胜出）。

## 探索实验官方结论
- **官方结论标签**：**部分成立**（12 种子 `4901..4912`，配对 $t$ 检验 `df=11, t_crit=2.201`）
- **结果数据与图表**：`results.json`、`benchmark_plot.png`（已视觉复验无遮挡）

## V3 评审修复与验证记录
采纳 3 名评审高优意见：扩大非边界超参数网格、改用 3 留出种子无发散筛选、增加 RLS 协方差对称化保护 P=0.5(P+P^T)、真实记录 ceiling_censored_count（R2 LMS 为 1/12），并诚实说明历史 slug 含 apa 而实测基线为 Sign-LMS。

## 权威参照
- [Haykin — Adaptive Filter Theory (5th ed.)](https://www.pearson.com/en-us/subject-catalog/p/adaptive-filter-theory/P200000003235)
- [Sayed — Fundamentals of Adaptive Filtering](https://onlinelibrary.wiley.com/doi/book/10.1002/0471221104)
- [Widrow & Stearns — Adaptive Signal Processing](https://www.pearson.com/en-us/subject-catalog/p/adaptive-signal-processing/P200000003198)
