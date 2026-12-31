# Chimp (N=1) XOR vs Gorilla XOR / Delta-Varint / Raw-64 浮点时序压缩 12 种子探索实验

- **项目编号**：`P15` (`chimp-xor-vs-gorilla-delta-raw64-float-lab--gem66n9--p15`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`run_experiment.py`
- **当前阶段**：`V3`（已完成，独立评审数：3）

## 项目简介

在 12 组随机种子（401..412，N=4,000 IoT 浮点遥测序列）与 100% IEEE-754 逐位无损往返断言下，对比 Chimp(N=1) XOR、Gorilla XOR、定点量化 Delta-Varint(1e-3) 与 Raw-64。实测无损 Chimp(N=1)（38.135 b/v, 1.678×）显著优于无损 Gorilla（40.957 b/v, t=-24.361）与 Raw-64（64.0 b/v, t=-291.244），但逊于定点量化 Delta-Varint（8.621 b/v, t=+362.725）。官方结论：有条件成立。

## 官方实验结论

- **官方结论标签**：`有条件成立`
- **实验产物**：`results.json`、`benchmark_plot.png`（12 种子可复现实验 + 配对 $t$ 检验 `df=11, t_crit=2.201` + 3 名独立评审交叉复核）

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：3 名独立评审员（A/B/C）交叉评审均评 PASS_WITH_MINOR_FIXES：确认无损逐位往返验证与视觉图表无误，建议明确标注实现为 Chimp (N=1) 变体、为 delta_varint_bits 增加空输入守卫并报告实测最大量化误差。
- **V3**：已明确标注 Chimp (N=1) 并同步更新图表标签、为 delta_varint_bits 补齐空输入守卫与最大量化误差度量（本遥测集为 0.0），重跑 12 种子并视觉复验 benchmark_plot.png 通过，结论保持「有条件成立」。

## 权威参照（≥3）

- [Liakos, P., Papakonstantinopoulou, K., & Kotidis, Y. (2022) — Chimp: Efficient Lossless Floating Point Compression for Time Series Databases, PVLDB 15(11), 3058–3070](https://doi.org/10.14778/3551793.3551852)
- [Pelkonen, T. et al. (2015) — Gorilla: A Fast, Scalable, In-Memory Time Series Database, PVLDB 8(12), 1816–1827](https://doi.org/10.14778/2824032.2824078)
- [IEEE Std 754-2019 — IEEE Standard for Floating-Point Arithmetic](https://doi.org/10.1109/IEEESTD.2019.8766229)
