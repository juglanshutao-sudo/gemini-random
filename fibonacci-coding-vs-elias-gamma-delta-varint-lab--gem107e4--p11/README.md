# Zeckendorf Fibonacci Coding vs Elias Gamma/Delta & LEB128 12 种子对照实验

- **项目 ID**：`fibonacci-coding-vs-elias-gamma-delta-varint-lab--gem107e4--p11`
- **批次 / 槽位**：`20270102-gem-107e4` / `P11`
- **类别**：`D`（探索研发与对照实验）
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成，独立评审数：3）

## 项目简介

12 种子（df=11, t_crit=2.201）通用整数编码对照实验：Fibonacci 编码在几何分布上压缩率大幅优于 LEB128（3.30 vs 8.00 bpi, t=-382.0），单比特翻转爆炸半径较 Elias-Delta 降低 79.9%（2.11 vs 10.48 symbols, t=-6.41），略低于 80% 预设阈值且在重尾分布上比 Elias-Delta 多耗 9.2% 比特；官方结论：有条件成立。

## 探索实验官方结论与复现

- **官方结论标签**：`有条件成立`
- **独立评审人数**：3 名独立只读子智能体（Reviewer-A / Reviewer-B / Reviewer-C）
- **复现命令**：`python3 experiment.py`（12 种子 `df=11, t_crit=2.201`，结果保存于 `results.json` 与 `benchmark_plot.png`）

![Benchmark Plot](benchmark_plot.png)

## 迭代记录（V0–V3）

- **V0**：完成全历史 1,696 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并通过初始单元测试/实验运行。
- **V2**：完成 3 名独立只读子智能体深度评审。
- **V3**：应用 Reviewer-A/B/C 三方修复：动态扩展 `FIBS` 数组并增加 `2.5e9` 大整数无损回环断言（修复 `n >= 1.83e9` 静默截断）、将单比特翻转试验增至 32 次、补全 3 组配对 t 检验并在图表 Panel 3 增加标准差误差棒；12 种子全量复验并视觉验收图表。

## 权威参照（References）

- [Fraenkel & Klein (1996): Robust universal complete codes for transmission and compression (Discrete Applied Mathematics)](https://doi.org/10.1016/0166-218X(94)00138-4)
- [Elias (1975): Universal codeword sets and representations of the integers (IEEE Trans. Info. Theory)](https://doi.org/10.1109/TIT.1975.1055349)
- [DWARF Debugging Standard: LEB128 Variable-Length Integers](https://dwarfstd.org/)
