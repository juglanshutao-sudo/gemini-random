# P15 — tANS (有限状态熵 FSE) vs 规范霍夫曼、RLE 与原始定长编码 12 种子压缩探索实验室

- **项目 ID**: `tans-fse-vs-huffman-rle-raw-entropy-lab--gem87j2--p15`
- **批次**: `20270101-gem-87j2` | **分类**: `D` (探索研发与对照基准实验室) | **状态**: `已完成 (V3)`
- **入口文件**: `experiment.py` | **独立评审**: `3 名`
- **探索研发官方结论**: `有条件成立`

## 概述

12 种子（N=4096 符号，L=256 状态表，全量无损往返校验通过）熵编码对照实验：偏态非二进 i.i.d. 流（p0=0.72, H=1.4448）中 tANS 以 1.4633 b/sym（仅高于熵 +0.0185）显著突破霍夫曼整数码长下限 1.6026 b/sym（t=57.76）；但在强相关马尔可夫突发流（p_stay=0.90）中 RLE（1.1002 b/sym）大幅超越零阶无记忆 tANS（3.0045 b/sym, t=89.84）；均匀不可压缩流中 tANS 帧开销（3.0172）高于霍夫曼（3.0078, t=39.44）与原始 3-bit。官方结论：有条件成立。

## 12 种子对照实验图表

![基准实验三联图](benchmark_plot.png)

完整 12 种子逐项原始统计结果与配对 $t$ 检验（$df=11, t_{\text{crit}}=2.201$）见同目录 `results.json`，复现命令：`python3 experiment.py`。

## 验证与 V3 迭代记录

- **实测验证**: 12 种子无损往返全通过；verdict=有条件成立（H1_t=57.76 成立，H2 RLE 胜出 t=89.84，H3 帧开销 t=39.44）。
- **V3 修复与复验**: 根据 3 名独立评审意见修复：将 Panel A 纵轴标签修正为 'Bits per Symbol (capped at 6.2)' 与 ax.set_ylim(0, 6.2) 严格一致，重跑 12 种子并视觉复验图表。

## 参考来源

- [Duda, J. (2013) — Asymmetric Numeral Systems: Entropy Coding Combining Speed of Huffman Coding with Compression Rate of Arithmetic Coding, arXiv:1311.2540](https://arxiv.org/abs/1311.2540)
- [Collet, Y. — Finite State Entropy (FSE) Reference Implementation & Zstandard (RFC 8878)](https://www.rfc-editor.org/rfc/rfc8878)
- [Huffman, D. A. (1952) — A Method for the Construction of Minimum-Redundancy Codes, Proc. IRE 40(9): 1098-1101](https://doi.org/10.1109/JRPROC.1952.273898)
