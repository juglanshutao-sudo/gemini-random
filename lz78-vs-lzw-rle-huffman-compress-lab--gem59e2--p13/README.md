# 无损压缩算法：LZ78 vs LZW、Huffman 与 RLE 12 种子探索实验

- **项目 ID**：`lz78-vs-lzw-rle-huffman-compress-lab--gem59e2--p13`
- **所属批次**：`20261231-gem-59e2`（P13）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

在 12 种子（4,096 B/流）3 类字节流上评估 LZ78 是否严格优于 LZW、规范 Huffman 与 RLE。实测 LZ78 严格胜场 0/3：高游程位图流 RLE 最优（0.4827 vs LZ78 0.9322 bpb）；结构化日志流 LZW 最优（2.8368 vs LZ78 4.0227 bpb）；偏斜独立同分布符号流 Huffman 最优（2.2599 vs LZ78 3.7565 bpb）。官方结论：已否证。

## 探索研发结论

- **官方结论标签**：`已否证`
- **独立评审人数**：3 名（A/B/C 全部独立复现与图表验收）
- **基准对比图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）评定 PASS_WITH_FIXES：逐比特复现 12 种子 bpb 统计与无损回环校验，认可“已否证”结论；建议在 `lzw_decode` 增加空码列表保护并在 `huffman_bits` 断言最大码长 ≤ 15 匹配 4-bit 头部模型。
- **V3**：在 `lzw_decode` 增加 `if not codes: return b""` 保护、在 `huffman_bits` 增加 `max_len <= 15` 断言，重跑 12 种子实验并复验所有数据与图表完全一致。

## 权威参照（≥ 3 项）

- [Ziv, J. & Lempel, A. (1978) — Compression of Individual Sequences via Variable-Rate Coding, IEEE Trans. Info. Theory 24(5)](https://ieeexplore.ieee.org/document/1055934)
- [Welch, T. A. (1984) — A Technique for High-Performance Data Compression, IEEE Computer 17(6)](https://ieeexplore.ieee.org/document/1659158)
- [Huffman, D. A. (1952) — A Method for the Construction of Minimum-Redundancy Codes, Proc. IRE 40(9)](https://ieeexplore.ieee.org/document/4051119)
