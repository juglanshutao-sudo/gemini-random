# Simple-9 vs LEB128 Varint / Elias-Delta / Fixed-32 整数压缩 12 种子多工况探索实验

- **项目编号**：`simple9-vs-varint-elias-delta-fixed32-lab--gem65m8--p11`
- **所属批次**：`20261231-gem-65m8`（槽位 `P11`）
- **类别**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方实验结论**：`有条件成立`

## 项目简介

在 12 组随机种子（101..112）与 36/36 无损编解码往返校验下，对比 Simple-9 与 LEB128 Varint、Elias-Delta、Fixed-32 在小几何分布、突发 Zipf 与大范围均匀分布 [2^20, 2^28) 下的每整数比特数（bpi）。实测 Simple-9 在小几何分布（3.69 vs 8.00 bpi, t=-455.324）显著优于 Varint，但在突发 Zipf 下略逊于 Varint（9.70 vs 9.33 bpi），在大范围均匀分布下退化为 32.00 bpi 与 Fixed-32 持平。官方结论：有条件成立。

## 实测验证结果

12 种子（101..112），36/36 无损往返校验通过；Small Geometric: S9=3.69 vs Varint=8.00 bpi (t=-455.324)；Bursty Zipf: S9=9.70 vs Varint=9.33；Large Uniform: S9=32.00 与 Fixed-32 持平。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）全覆盖审核：评审员 B、C 评 PASS（图表清晰无重叠、结论诚实）；评审员 A 评 NEEDS_FIX (MEDIUM)，指出编码器未显式拒绝负整数且 L147 注释范围写为 [0, 2^28) 与实际代码 [0, 2^24) 不一致。
- **V3**：已在 encode_simple9 / encode_varint / encode_elias_delta 中新增负整数 ValueError 防御校验并修正 L147 注释为 [0, 2^24)；复验负整数边界全部抛出 ValueError，重跑 12 种子实验（roundtrip_checks=36）完全复现。官方结论保持“有条件成立”。

## 参考资料

- [Anh, V. N. & Moffat, A. (2005) — Inverted Index Compression Using Word-Aligned Binary Codes, Information Retrieval 8(1), 151–166](https://doi.org/10.1023/B:INRT.0000048490.99518.5c)
- [Elias, P. (1975) — Universal Codeword Sets and Representations of the Integers, IEEE Trans. Information Theory 21(2), 194–203](https://doi.org/10.1109/TIT.1975.1055349)
- [Lemire, D. & Boytsov, L. (2015) — Decoding Billions of Integers per Second Through Vectorization, Software: Practice and Experience 45(1), 1–29](https://doi.org/10.1002/spe.2203)
