# Levenshtein 通用编码 vs Elias Gamma / Delta / Fibonacci 码长缩放实验室

- **项目编号**：`levenshtein-coding-vs-elias-gamma-delta-fib-lab--gem90m5--p13`（批次 `20270101-gem-90m5` · 槽位 `P13`）
- **分类**：D · 探索性算法与系统基准实验
- **配额标签**：探索研发（官方结论：**已否证**）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审 3 次）

## 简介

12 种子无损前缀码验证（4,000 正整数×3 分布）：假设「Levenshtein 编码在 [10^5, 10^8] 大整数区显著短于 Elias Gamma 与 Fibonacci」被实证否证——虽大幅优于 Elias Gamma（37.67 vs 50.35 bpi，t=-1779.7），但劣于 Elias Delta（33.67 bpi，恒差 +4.00 bpi）及 Fibonacci（37.37 bpi，t=+77.28），理论超越点位于 ~2^255，官方结论：已否证。

## 实证结果与图表

- 官方结论：**已否证**（12 种子配对 $t$ 检验，df=11，$|t_{crit}|=2.201$）
- 原始数据：`results.json`
- 可视化图表：`benchmark_plot.png`

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 3 份独立评审核查。
- **V3**：根据 3 名独立评审为 enc_gamma / enc_delta / enc_fibonacci 补齐 x < 1 域守卫以杜绝静默编码错乱、清理死代码并注明正整数约定与 ~2^255 理论交点。

## 权威参照

- [V. I. Levenshtein, On the Redundancy and Delay of Decodable Coding of Natural Numbers (1968)](https://en.wikipedia.org/wiki/Levenshtein_coding)
- [P. Elias, Universal Codeword Sets and Representations of the Integers (IEEE TIT 1975)](https://ieeexplore.ieee.org/document/1055349)
- [A. S. Fraenkel & S. T. Klein, Robust Universal Complete Codes for Transmission and Compression (DAM 1996)](https://www.sciencedirect.com/science/article/pii/0166218X9400138R)
