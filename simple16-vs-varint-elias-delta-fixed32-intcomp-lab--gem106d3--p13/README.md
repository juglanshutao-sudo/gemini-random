# Simple-16 vs Varint (LEB128) / Elias-Delta / Fixed-32 无损整数压缩 12 种子探索实验

- **项目编号**：`simple16-vs-varint-elias-delta-fixed32-intcomp-lab--gem106d3--p13`（Batch 106 / `20270102-gem-106d3` / `P13`）
- **类别**：`D` — 探索研发与对照实验
- **入口文件**：`experiment.py`
- **探索研发项目**：是（3 名独立评审）
- **真实需求证据**：否
- **官方实验结论**：`有条件成立`
- **当前状态**：`V3 已完成`

## 项目概述

12 种子（每工作负载 N=12,000 整数，覆盖 Zipf 1.2/1.8/2.5 与 Uniform [0..1M]）无损往返对照实验：在偏斜 Zipf(1.8) 倒排索引间隙上，Simple-16 将码率降至 4.7844 b/int，较 Varint（8.1094 b/int）压缩率提升 41.0%（配对 t=311.111, df=11），且解码快于 Elias-Delta 6×；但在大范围 Uniform [0..1M] 上 Simple-16 退化至 31.9909 b/int，劣于 Varint（23.8747 b/int）。官方结论：有条件成立。

## 基准实验图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：3 名独立评审（A=PASS_WITH_FIXES，B/C=PASS）指出：代码注释中样本量描述需与实际 `N=12,000` 保持完全一致。
4. **V3（修复与复验）**：修正模块文档字符串与 `N=12,000` 保持一致，重跑 12 种子无损往返断言实验并复核图表清晰度。

## 权威参照（≥3）

- [Zhang, J., Long, X. & Suel, T. (2008) — Performance of Compressed Inverted List Caching in Search Engines (WWW)](https://dl.acm.org/doi/10.1145/1367497.1367550)
- [Lemire, D. & Boytsov, L. (2015) — Decoding Billions of Integers per Second Through Vectorization (SPE)](https://arxiv.org/abs/1209.2137)
- [Elias, P. (1975) — Universal Codeword Sets and Representations of the Integers (IEEE Trans. IT)](https://ieeexplore.ieee.org/document/1055349)
