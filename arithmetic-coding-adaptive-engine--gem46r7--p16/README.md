# 自适应整数区间算术编码（Arithmetic Coding）无损编解码引擎与基准器

- **项目编号**：`arithmetic-coding-adaptive-engine--gem46r7--p16`（批次 `20261231-gem-46r7` · 槽位 `P16`）
- **分类**：E · 经典算法引擎与零依赖命令行工具
- **状态**：已完成（V0–V3，独立评审 1 份）
- **入口文件**：`arith_codec.py`

## 项目概述

纯 Python 32 位整数区间自适应算术编解码引擎（E1/E2/E3 重归一化与 Fenwick 树 O(log A) 频率维护），95/5 偏斜数据压缩至 0.544 bits/sym 突破 Huffman 1 bit/sym 下界。

## V3 独立评审修复记录

V3 将自适应频率表升级为 O(log A) Fenwick 树（BIT）并接通 encode/decode 文件命令行接口，全部无损往返与压缩基准通过。

## 权威参照（References）

- [I. H. Witten, R. M. Neal & J. G. Cleary, Arithmetic Coding for Data Compression (CACM, 1987)](https://dl.acm.org/doi/10.1145/214762.214771)
- [A. Moffat, R. M. Neal & I. H. Witten, Arithmetic Coding Revisited (ACM TOIS, 1998)](https://dl.acm.org/doi/10.1145/290159.290162)
- [P. M. Fenwick, A New Data Structure for Cumulative Frequency Tables (Software: Practice and Experience, 1994)](https://onlinelibrary.wiley.com/doi/10.1002/spe.4380240306)
