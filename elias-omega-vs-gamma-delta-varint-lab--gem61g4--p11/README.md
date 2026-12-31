# Elias Omega vs Gamma/Delta/LEB128 通用整数变长编码 12 种子探索实验

- **项目编号**：`elias-omega-vs-gamma-delta-varint-lab--gem61g4--p11`（批次 `20261231-gem-61g4` · 槽位 `P11`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **当前阶段**：V3（已完成）
- **官方实验结论**：`已否证`（12 种子 `SEEDS=6101..6112`，`df=11, t_crit=2.201`，3 名独立评审交叉核验）
- **实测数据与图表**：`results.json`、`benchmark_plot.png`

## 项目概述

在 12 种子（SEEDS=6101..6112）× 3 分布（small_geom 截断 k<64、medium_zipf、heavy_loguniform 上限 10^7）上验证“Elias Omega 至少在 2/3 场景下以最低平均位宽击败 Gamma/Delta/LEB128”的假设。实测 Omega 0/3 胜出：small_geom 中 Gamma 最优（2.087 vs Omega 2.175, t=+83.88）；medium_zipf 中 Delta 最优（8.111 vs Omega 8.617, t=+99.70）；heavy_loguniform 中 LEB128（17.490）与 Delta（17.842）均优于 Omega（19.243, t=+347.74）。官方结论：已否证。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：3 名独立评审员（A/B/C）完成交叉核验：评审员 B/C 均评 PASS（评审员 C 逐比特复现 12 种子均值与全部配对 t 统计量至 0.000e+00，确认“已否证”结论诚实严谨、图表清晰）；评审员 A 评 PASS_WITH_FIXES，建议为 `decode_gamma/delta/omega` 增加截断位串越界保护。
- **V3**：已为 `decode_gamma`/`decode_delta`/`decode_omega` 补充截断位串 `ValueError` 防护并重跑 `experiment.py` 确认全部 12 种子实测数据与“已否证”结论逐比特一致。

## 权威参考资料

- [Elias, P. (1975) — Universal Codeword Sets and Representations of the Integers, IEEE Trans. Info. Theory 21(2):194–203](https://ieeexplore.ieee.org/document/1055349)
- [Fenwick, P. (2003) — Universal Codes, in Lossless Compression Handbook, Academic Press](https://www.sciencedirect.com/book/9780126208610/lossless-compression-handbook)
- [DWARF Debugging Information Format Committee — LEB128 Variable-Length Integer Encoding](https://dwarfstd.org/doc/DWARF5.pdf)
