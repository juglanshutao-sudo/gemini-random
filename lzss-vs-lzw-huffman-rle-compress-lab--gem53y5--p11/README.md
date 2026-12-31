# LZSS 滑动窗口压缩 vs LZW-12、范式 Huffman 与 RLE 探索实验

- **项目编号**：`lzss-vs-lzw-huffman-rle-compress-lab--gem53y5--p11`（P11 / 批次 `20261231-gem-53y5`）
- **分类**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方结论标签**：`有条件成立`

## 项目摘要

在 3 类 8KB 工况 × 12 种子上严格验证四类无损编解码器可逆回环并对照压缩率。官方结论：有条件成立（V3 将 LZSS 窗口对齐至 4096B 后，在结构化日志 0.1658 vs LZW-12 0.2904 [t=-388.43] 及稀疏遥测 0.1948 vs 0.1992 [t=-3.467] 均显著胜出；但在偏态独立字节流上，0 阶范式 Huffman 0.4132 显著优于 LZSS 0.6523 [t=+427.48]，且需注明 LZW 为固定 12 位码宽基线）。

## 基准对比图表

![Benchmark Plot](benchmark_plot.png)

## 迭代记录（V0—V3）

1. **V0**：完成历史 832 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值实验验证。
3. **V2**：组织 3 名独立只读评审员审查代码、边界条件与统计公平性。
4. **V3**：采纳独立评审员 A/B/C 意见：将 lzss_compress 默认窗口由 2048 对齐为假设声明的 4096B，重跑 12 种子实验并视觉复验 benchmark_plot.png；在文档中显式披露 LZW 固定 12 位码宽与 8KB 合成样本边界，最终确立「有条件成立」。

## 权威参照（≥ 3 项）

- [Storer & Szymanski (1982) — Data Compression via Textual Substitution, JACM 29(4)](https://doi.org/10.1145/322344.322346)
- [Welch (1984) — A Technique for High-Performance Data Compression, IEEE Computer 17(6)](https://doi.org/10.1109/MC.1984.1659158)
- [Huffman (1952) — A Method for the Construction of Minimum-Redundancy Codes, Proc. IRE](https://doi.org/10.1109/JRPROC.1952.273898)
