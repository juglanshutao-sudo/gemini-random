# 最长递增子序列（LIS）算法跨输入分布基准台 (O(n^2) DP vs Patience Binary vs Fenwick BIT vs Segment Tree)

- **批次 / 槽位**：`20270101-g45f` / `P03`
- **分类**：`F`（探索研发：`True`，真实需求：`False`）
- **入口**：`src/benchmark.py`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

在序列长度 n=250..8000 与均匀随机、近有序（2% 局部交换）、严格递减三种分布下，定量评测 O(n^2) 动态规划（截断于 n<=2000）、Patience 排序二分、离散化 Fenwick 树状数组与非递归线段树的真实 CPU 耗时与常数因子差距。

## 核心机制与 V2 整改结论

V2 引入 3 次中位数校准、GC 回收与 50000 循环上限大幅收紧 IQR 波动（R2 P1），并修正图例/标注中的 LaTeX 数学排版（R3 P2）；实测 n=8000 均匀随机下 Patience Binary 仅 0.7170 ms（IQR 0.0006），较同为 O(n log n) 的 Fenwick BIT（5.0914 ms）快 7.10×、较 Segment Tree（11.9902 ms）快 16.72×；严格递减序列下 tails 长度为 1，Patience Binary 进一步降至 0.2411 ms（较线段树快 29.89×）。

## V2 基准实验图表

![Benchmark](assets/benchmark.png)

## 真实参照项目与差距分析

- https://github.com/python/cpython
- https://github.com/atcoder/ac-library
- https://github.com/kth-competitive-programming/kactl

**差距分析**：AtCoder Library 与 KACTL 提供编译期 C++ 模板实现并支持路径回溯；本项目在 Python 解释器下定量揭示了 `bisect_left` C 扩展路径对比纯 Python 离散化+树结构 7×–30× 的真实常数差距。

## 独立对抗评审与验收

- **评审覆盖**：3 independent reviewers (R1 Algorithm Correctness, R2 Benchmark Methodology, R3 Visualization & Data Integrity)
- **评审与整改摘要**：R1 验证四算法在随机/重复/单调序列上结果完全一致；R2 指出 n=2000 DP 存在 17.7% IQR 尖峰及元数据缺失；R3 指出 ASCII `O(n^2)` 与 `<=` 应改为 LaTeX。V2 全面修复，IQR 收敛且图表清晰无重叠。
- **视觉验证状态**：`passed_real_png_visual_inspection`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
