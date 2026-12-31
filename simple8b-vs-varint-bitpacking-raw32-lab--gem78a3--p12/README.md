# 倒排索引整数压缩探索实验：Simple-8b vs LEB128 Varint / BitPack128 / Raw-32

- **项目编号**：`simple8b-vs-varint-bitpacking-raw32-lab--gem78a3--p12`
- **所属批次**：`20270101-gem-78a3`（P12）
- **类别**：E · 探索研发与统计基准实验
- **当前阶段**：V3（已完成）
- **独立评审人数**：3
- **官方实验结论**：`有条件成立`

## 项目简介

12 种子（2001–2012，N=10,000）无损整数压缩对照实验。Simple-8b 在稠密小整数上比 Varint 节省 54.79% 比特宽度（3.617 vs 8.000 bpi, t=-754.011），在 3% 大异常值混合分布上大幅优于 BitPack128（6.380 vs 18.605 bpi, t=-248.731）；但在均匀 16-bit 分布上因 60-bit 载荷截断劣于 BitPack128（20.921 vs 16.063 bpi, t=+583.048），诚实判定「有条件成立」。

## V3 评审修复与复验记录

响应三名独立评审意见：(1) 实现真实位级 `bitpack_block_encode` 与 `bitpack_block_decode` 并执行 `assert dec_bp == nums` 100% 无损校验及 `BitPack128` 解码耗时对比（三者均入图）；(2) `simple8b_encode` 增加 `>= 2^60` 越界防护；(3) 补齐 `已否证` 判定分支。复跑 12 种子实验并视觉复查图表，维持「有条件成立」。

## 权威参照

- [Anh, V. N. & Moffat, A. (2010) Index compression using 64-bit words — Software: Practice and Experience](https://onlinelibrary.wiley.com/doi/10.1002/spe.948)
- [Lemire, D. & Boytsov, L. (2015) Decoding billions of integers per second through vectorization — SPE](https://arxiv.org/abs/1209.2137)
- [Protocol Buffers Encoding — Base 128 Varints](https://protobuf.dev/programming-guides/encoding/#varints)
