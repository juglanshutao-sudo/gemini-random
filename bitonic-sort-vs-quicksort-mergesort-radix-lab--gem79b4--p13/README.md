# Bitonic Sort 双调排序网络 vs Quicksort / MergeSort / LSD Radix 探索实验

- **项目编号**: `bitonic-sort-vs-quicksort-mergesort-radix-lab--gem79b4--p13`
- **所属批次**: `20270101-gem-79b4` (`P13`, 类别 `E`)
- **探索研发**: 是 | **真实需求证据**: 否 | **独立评审数**: 3
- **官方结论标签**: **已否证**

## 项目简介
12 种子可复现排序基准实验，真实结论为「已否证」：Bitonic Sort 恒定执行 67,584 次比较，单线程耗时 5.813~6.300 ms，显著慢于 Quicksort（1.653~1.960 ms, t=+31.0~+140.6）、MergeSort（1.258~1.687 ms）与 LSD Radix（0.390~0.576 ms），证实其优势严格局限于 SIMD/GPU 并行与侧信道免疫场景。

## 可证伪假设与失败判据
- **假设**: 假设 H1：在 N=2048 单线程 CPU 环境下，数据无关的 Bitonic Sort 双调排序网络凭借固定比较模式可在三类输入（24 位随机、近乎有序、逆序）中比三路 Quicksort 更快。
- **失败判据**: 若 12 种子配对 t 检验（df=11, t_crit=2.201）表明 Bitonic Sort 在全部三类负载上均显著慢于 Quicksort，则诚实判定「已否证」。
- **12 种子实测结论**: `已否证`（详见 `results.json` 与 `benchmark_plot.png`）

## 验证与运行方式
- 入口文件: `experiment.py / results.json / benchmark_plot.png`
- 验证命令: `python3 experiment.py`

## V2 独立评审与 V3 修复复验
三名独立评审（Reviewer-A/B/C）均给 PASS_WITH_FIX → V3 已加入 2 的幂断言、u24 负值范围校验、将 random_u32 更名为 random_u24、改报 12 种子均值比较次数并补齐 t_bitonic_vs_radix。

## 权威参照
- [Batcher (1968) — Sorting Networks and Their Applications (AFIPS)](https://dl.acm.org/doi/10.1145/1468075.1468121)
- [Knuth — The Art of Computer Programming, Vol. 3: Sorting and Searching (Section 5.3.4 Networks for Sorting)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Wikipedia — Bitonic Sorter](https://en.wikipedia.org/wiki/Bitonic_sorter)
