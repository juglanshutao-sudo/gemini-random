# EWAH 64-bit 压缩位图 vs Roaring / Pure-RLE / Raw Bitset 多负载探索评测

- **项目编号**: `ewah-bitmap-vs-roaring-rle-bitset-lab--gem79b4--p11`
- **所属批次**: `20270101-gem-79b4` (`P11`, 类别 `E`)
- **探索研发**: 是 | **真实需求证据**: 否 | **独立评审数**: 3
- **官方结论标签**: **部分成立**

## 项目简介
12 种子可复现压缩位图对照实验，真实结论为「部分成立」：EWAH-64 在聚集突发（422.67 B vs 8192 B, t=-1250.093）与稀疏均匀（3834.0 B vs 8192 B, t=-216.429）显著优于 Raw Bitset，但在全部 3 类负载上均逊于标准 Roaring-64K（58.67 B / 644.0 B / 8196.0 B）。

## 可证伪假设与失败判据
- **假设**: 假设 H1：在 65,536-bit 域上的三类分布（聚集突发、稀疏均匀、稠密随机）中，EWAH-64 压缩位图在编码体积上同时显著优于 Raw Bitset（8,192 B）与标准 64K Roaring 容器。
- **失败判据**: 若 12 种子配对 t 检验（df=11, t_crit=2.201）显示 EWAH-64 在全部 3 类负载上均无法显著击败 Roaring-64K，则整体假设不成立，仅视击败 Raw Bitset 的负载数判定为部分成立或已否证。
- **12 种子实测结论**: `部分成立`（详见 `results.json` 与 `benchmark_plot.png`）

## 验证与运行方式
- 入口文件: `experiment.py / results.json / benchmark_plot.png`
- 验证命令: `python3 experiment.py`

## V2 独立评审与 V3 修复复验
三名独立评审（Reviewer-A/B/C）指出死分支 verdict、4×16K 非标准 Roaring 切分与零方差伪 t=8e12 问题 → V3 已全部修复为标准单 64K Roaring 容器、确定性方差守护（t=null）与正确分支顺序，图表视觉检查通过。

## 权威参照
- [Lemire, Kaser, Aouiche (2010) — Sorting improves word-aligned bitmap indexes (EWAH)](https://arxiv.org/abs/0901.3751)
- [Chambi, Lemire, Kaser, Godin (2016) — Better bitmap performance with Roaring bitmaps](https://arxiv.org/abs/1402.6407)
- [Git Core — EWAH Compressed Bitmap Implementation (ewah_bitmap.c)](https://github.com/git/git/tree/master/ewah)
