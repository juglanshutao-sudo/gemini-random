# 块压缩算法探索实验：LZ4-Style Hash-Match vs RLE / Static Huffman / Raw

- **项目编号**：`lz4-vs-rle-huffman-raw-block-comp-lab--gem78a3--p15`
- **所属批次**：`20270101-gem-78a3`（P15）
- **类别**：E · 探索研发与统计基准实验
- **当前阶段**：V3（已完成）
- **独立评审人数**：3
- **官方实验结论**：`成立`

## 项目简介

12 种子（4001–4012，16KB 块）无损块压缩对比实验。LZ4-Lite 在结构化 JSON 日志上压缩体积比显著低于静态 Huffman（0.1844 vs 0.6155, t=-541.753）且解压更快（0.638ms vs 4.196ms, t=-95.644）；在稀疏传感器零游程上 RLE 体积最小（0.0159）；在随机高熵块上三类压缩器均高于 Raw（1.0079 / 1.9919 / 1.0315 > 1.0），主假设「成立」。

## V3 评审修复与复验记录

响应三名独立评审意见：(1) 修正 docstring 32KB→16KB；(2) 修复单符号输入 `huffman_compress` 返回值类型契约；(3) 将 `RLE > 1.0` 纳入 `rand_expands` 判定；(4) 对齐 `lz4_lite_compress` 匹配上界 `mlen < 131` 并增加解码偏移越界防护；(5) 补充纯 Python 位串 Huffman 解码上界说明。复跑 12 种子实验并视觉复查图表，维持「成立」。

## 权威参照

- [LZ4 Block Format Description — Official Specification](https://github.com/lz4/lz4/blob/dev/doc/lz4_Block_format.md)
- [Huffman, D. A. (1952) A Method for the Construction of Minimum-Redundancy Codes — Proc. IRE](https://ieeexplore.ieee.org/document/4051119)
- [Salomon, D. — Data Compression: The Complete Reference (Springer)](https://link.springer.com/book/10.1007/978-1-84628-603-2)
