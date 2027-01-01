# Patience Sort vs Natural Timsort / Mergesort / Quicksort 12 种子比较开销探索实验

- **项目编号**：`patiencesort-vs-timsort-mergesort-quicksort-lab--gem100x6--p11`
- **所属批次**：`20270102-gem-100x6`（槽位 `P11`，类别 `D · 探索研发与对照实验`）
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名（已完成 V0—V3 迭代闭环）
- **官方实验结论**：`部分成立`

## 项目简介

12 种子（N=2000）比较计数对照实验：检验 Patience Sort 在近乎有序、随机均匀与逆序微扰三类输入下相对 Natural Timsort、Mergesort 与 RandQuicksort 的比较优势。实测近乎有序下 Patience 比较数（42,188.25）反高于 Mergesort（11,219.92，-276.01%）与 Quicksort（36,608.50，-15.24%），但在均匀随机与逆序噪声下显著少于 Quicksort。官方结论：部分成立。

## V0—V3 迭代记录

- **V0**：完成全历史 1,584 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行自动化测试/12 种子基准实验。
- **V2**：组织 3 名独立只读子智能体完成代码、安全与实验统计评审。
- **V3**：综合 3 名独立评审（Reviewer-A/B/C）修复 benchmark_plot.png 每柱独立误差棒标签偏移并重跑实验，视觉复检柱顶标注零重叠，12 种子配对 t 检验与数据完全自洽。

## 权威参照

- [Aldous, D. & Diaconis, P. (1999): Longest Increasing Subsequences: From Patience Sorting to the Baik-Deift-Johansson Theorem](https://doi.org/10.1090/S0273-0979-99-00796-X)
- [Peters, T. (2002): CPython listsort.txt (Timsort Design)](https://github.com/python/cpython/blob/main/Objects/listsort.txt)
- [Knuth, D. E. (1998): The Art of Computer Programming, Vol. 3 — Sorting and Searching](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
