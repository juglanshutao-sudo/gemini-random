# 熵编码对比：Canonical Huffman vs Fixed-Bit / Shannon-Fano / RLE 探索实验

- **项目 ID**：`canonical-huffman-vs-fixed-shannon-fano-rle-lab--gem77z2--p15`
- **所属批次**：`20270101-gem-77z2`（槽位 `P15`）
- **类别**：`E` — 探索研发与统计基准实验
- **属性标签**：探索研发（官方结论：有条件成立）
- **当前阶段**：`V3`（已完成，独立评审数：3）

## 项目简介

12 种子（7701–7712，ALPHABET=32, N=8000）比较 Canonical Huffman 与定长 5-bit、Shannon-Fano、RLE 在 Zipf 偏斜、Markov 突发与近均匀三类信源下的码长与冗余。Huffman 在三类信源均稳定优于 Shannon-Fano（t=-6.22~-23.19）并在 Zipf 下大幅领先定长与 RLE（3.796 vs 5.0 / 11.139 bps），但在强时序相关 Markov 突发信源下无记忆 Huffman（4.995 bps）被 RLE（2.305 bps，t=+236.33）大幅反超，故诚实判为「有条件成立」。

## 探索实验结论与图表

- **官方结论标签**：`有条件成立`
- **实验配置**：12 独立随机种子（7701–7712），配对 t 检验（df=11，t_crit=2.201），原始结果保存在 `results.json`，可视化图表保存在 `benchmark_plot.png`。

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代记录

- **V0**：需求立项、架构设计与参照调研
- **V1**：核心功能/实验脚本与可视化原型实现
- **V2**：自动化单测/12种子基准实验、图表检查与独立评审
- **V3**：响应独立评审 Minor 建议：为 `shannon_fano_codes` 添加单符号信源 `'0'` 边界守卫并清理 `canonical_huffman_codes` 冗余未用堆变量，复跑 12 种子实验并视觉复查图表通过。

## 权威参照（≥ 3）

- [Huffman, D. A. (1952) A Method for the Construction of Minimum-Redundancy Codes — Proc. IRE](https://ieeexplore.ieee.org/document/4051119)
- [Cover, T. M. & Thomas, J. A. — Elements of Information Theory (2nd Ed., Ch. 5 Data Compression)](https://onlinelibrary.wiley.com/doi/book/10.1002/047174882X)
- [RFC 1951 — DEFLATE Compressed Data Format Specification (Canonical Huffman Codes)](https://datatracker.ietf.org/doc/html/rfc1951)
