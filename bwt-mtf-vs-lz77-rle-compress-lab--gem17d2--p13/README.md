# 探索研发：无损压缩 BWT+MTF+RLE vs LZ77 vs Zlib vs Raw RLE 基准实验室

- **项目 ID**：`bwt-mtf-vs-lz77-rle-compress-lab--gem17d2--p13`
- **批次**：`20261230-gem-17d2`（槽位 `P13`）
- **类别**：`E` — 探索性算法与基准研究
- **入口文件**：`compress_lab.py`
- **独立评审数**：3 名
- **官方实验结论**：`成立`

## 项目简介

12 种子可复现实验对比 BWT+MTF+RLE+Huffman、Zlib Deflate、LZ77 与 Raw RLE 在结构化日志、DNA 序列及均匀随机噪声（香农不可压缩下界）上的压缩比特率。

## 基准实验图表

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：3 名独立评审（评审 #1/#2 MAJOR，评审 #3 MINOR）：H1/H2 数值全部达标，但指出 V1 缺少 BWT+MTF+RLE 的真实逆变换解码器与往返测试，且存在第 55 行无效重复排序。
- **V3（修复复验）**：删除第 55 行冗余排序，将 LZ77 最大匹配长度提升至 127，并完整实现 LF-mapping 逆 BWT、逆 MTF 与逆双射零游程 RLE 解码器，在 --self-test 中通过字节级无损往返断言；12 种子复测结果完全一致（日志 BWT 0.928 bpb、Zlib 0.785 bpb、较 Raw RLE 降幅 93.95%、随机噪声最低 8.022 bpb ≥8.0），官方结论「成立」。

## 真实权威参照

- [Burrows & Wheeler (1994) — A Block-Sorting Lossless Data Compression Algorithm (DEC SRC TR-124)](https://www.hpl.hp.com/techreports/Compaq-DEC/SRC-RR-124.pdf)
- [Ziv & Lempel (1977) — A Universal Algorithm for Sequential Data Compression (IEEE Trans. Inf. Theory)](https://ieeexplore.ieee.org/document/1055714)
- [Claude E. Shannon (1948) — A Mathematical Theory of Communication (Bell System Technical Journal)](https://ieeexplore.ieee.org/document/6773024)
