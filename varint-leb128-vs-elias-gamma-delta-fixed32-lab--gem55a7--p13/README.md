# LEB128 Varint vs Elias Gamma、Elias Delta 与定长 32 位整数编码探索实验

- **项目 ID**：`varint-leb128-vs-elias-gamma-delta-fixed32-lab--gem55a7--p13`
- **批次号**：`20261231-gem-55a7`（槽位 `P13`）
- **分类**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **状态**：已完成（V3，独立评审 3 份）

## 项目摘要

在 3 类 5,000 整数分布 × 12 种子上对比 LEB128 Varint、Elias Gamma、Elias Delta 与 Fixed-32（全部 100% 无损往返校验）。官方结论：有条件成立（几何小间隙 p=0.25 上 Elias Gamma 3.64 bpi 与 Delta 4.09 bpi 显著优于字节对齐 Varint 8.00 bpi [t=-496.23]；Zipf α=1.5 上 Delta 4.91 bpi 显著同时优于 Gamma 4.94 bpi 与 Varint 8.61 bpi [h2=True]；大范围均匀 uint32 [2²⁸,2³²) 上 Varint 膨胀至 40.0 bpi、Delta 40.35 bpi、Gamma 61.55 bpi，全部显著劣于定长 32.0 bpi）。

## 探索实验官方结论

- **官方结论标签**：`有条件成立`
- **复现命令**：`python3 experiment.py`（生成 `results.json` 与 `benchmark_plot.png`）

## V0–V3 迭代记录

- **V0**：完成历史 864 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 3 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 A/B/C 意见：在 results.json 顶层补齐 h2_zipf_delta_wins 布尔判定字段，为 paired_t_df11 增加 var_d > 1e-18 护栏与 deterministic 标记（清晰区分大整数 Varint 40 vs Fixed-32 32 的确定性差异），复跑 12 种子实验通过。

## 权威参照（≥ 3 项）

- [Elias, P. (1975) — Universal Codeword Sets and Representations of the Integers, IEEE Trans. Information Theory 21(2)](https://doi.org/10.1109/TIT.1975.1055349)
- [DWARF Debugging Information Format Standard — LEB128 Variable-Length Encoding](https://dwarfstd.org/doc/DWARF5.pdf)
- [Protocol Buffers Documentation — Base 128 Varints Encoding](https://protobuf.dev/programming-guides/encoding/#varints)
