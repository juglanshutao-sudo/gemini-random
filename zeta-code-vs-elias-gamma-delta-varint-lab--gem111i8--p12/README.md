# Boldi-Vigna Zeta (k=3) vs Elias Gamma / Delta / LEB128 通用整数编码 12 种子探索实验

- **项目 ID**: `zeta-code-vs-elias-gamma-delta-varint-lab--gem111i8--p12`
- **所属批次**: `20270102-gem-111i8`（槽位 `P12`，类别 `D · 探索研发与对照实验`）
- **入口文件**: `experiment.py`
- **当前状态**: `已完成（V3）`｜**独立评审**: `3 名`
- **官方实验结论**: **已否证**

## 项目简介

12 种子严格无损往返编码探索实验（N=4,000, df=11, t_crit=2.201）：在 Zipf(α=1.4) 分布上 Zeta(k=3) 均值 6.0769±0.0565 bpi 虽优于 Elias Gamma (6.2974, t=-22.94) 与 LEB128 (9.0932, t=-309.91)，但显著劣于 Elias Delta (5.9933±0.0696, t=+11.56)；在陡峭几何分布 Geo(p=0.45)（3.5966 vs Gamma 2.4594 / Delta 2.8594）与 Uniform[1,2^28]（37.1461 vs Varint 31.9440 / Delta 35.0052）上均未夺冠。按预注册失败判据，主假设被严格证伪。官方结论：已否证。

## 复现与基准可视化

运行 `python3 experiment.py` 可在 12 个固定随机种子上完整复现 `results.json` 与 `benchmark_plot.png`。

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 3 名独立评审（A PASS，B/C MINOR_FIX）：B 指出 k<1 缺少参数守卫及图表纵轴建议标明单位；C 指出结果中 Zeta 在 Zipf 上显著输给 Elias Delta 已触发预注册失败判据，原判「部分成立」过于宽容，应诚实定性为「已否证」。
- **V3**: 采纳 B/C 全部意见：增加 k>=1 校验、将官方结论按预注册失败判据诚实修正为「已否证」、更新图表标题 Verdict: Falsified 与纵轴单位 Bits / Integer (Lower is Better)，重跑 12 种子并视觉复检新图表通过。

## 权威参照（≥ 3 条）

- [Boldi, P. & Vigna, S. (2005) — Codes for the World Wide Web (Internet Mathematics, 2(4), 407–429)](https://doi.org/10.1080/15427951.2005.10129113)
- [Elias, P. (1975) — Universal Codeword Sets and Representations of the Integers (IEEE TIT)](https://doi.org/10.1109/TIT.1975.1055349)
- [Google Protocol Buffers — Base 128 Varints Encoding Specification](https://protobuf.dev/programming-guides/encoding/#varints)
