# Golomb-Rice 编码 vs 规范 Huffman、Elias Gamma 与定长编码探索实验

- **项目 ID**：`golomb-rice-vs-huffman-elias-gamma-fixed-coding-lab--gem52x4--p13`
- **所属批次**：`20261231-gem-52x4`（槽位 `P13`）
- **类别**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **独立评审份数**：3（状态：已完成 V3）
- **官方结论**：`有条件成立`

## 项目概述

在三类整数流工况（N=2000）× 12 种子上对比四种严格无损回环校验的熵编码器。官方结论：有条件成立（R1 几何分布 p=0.15 下 Golomb-Rice 以 4.109 bps 显著击败含紧凑码表头的 Huffman 4.222 bps [t=-31.859]、Elias Gamma 4.770 bps 与定长 6.003 bps；但 R2 重尾 Zipf 一元商爆炸反逊于 Elias Gamma 3.011 与 Huffman 3.606，R3 均匀分布 [0,63] 逊于定长 6.003 与密集头 Huffman 6.163）。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 3 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：采纳三名独立评审意见：增加 max(seq)<4096 显式断言，并为规范 Huffman 补充密集码长表头与稀疏表头取优（使 R3 均匀分布下 Huffman 降至 6.163 bps 反超 Golomb-Rice），重跑 12 种子并视觉复核图表确认「有条件成立」。

## 权威参照

- [Golomb (1966) — Run-Length Encodings, IEEE Trans. Information Theory 12(3):399-401](https://doi.org/10.1109/TIT.1966.1053907)
- [Rice (1979) — Some Practical Universal Noiseless Coding Techniques, JPL Publication 79-22](https://ntrs.nasa.gov/citations/19790014634)
- [Elias (1975) — Universal Codeword Sets and Representations of the Integers, IEEE Trans. Information Theory](https://doi.org/10.1109/TIT.1975.1055349)
