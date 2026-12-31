# 动态区间求和：Sqrt Decomposition vs Fenwick Tree / Segment Tree / Naive 探索实验

- **批次与槽位**：`20270101-gem-76y1` / `P15`
- **类别**：E（探索研发与统计基准实验）
- **状态**：已完成（V0–V3）
- **独立评审数**：3
- **官方实验结论**：`部分成立`

## 项目概述

12 种子可复现实验（N=16,384, Q=10,000）在均衡 50/50 与更新密集 95/5 两种负载下比较分块（Sqrt Decomposition）、树状数组（Fenwick）、迭代线段树与朴素数组。均衡负载下 Fenwick (10.78ms) 显著领先 Sqrt (14.16ms, 1.31×, t=14.31) 与 SegTree (15.19ms, 1.41×, t=9.45)，但未达 2.0× 预设门槛；更新密集 95/5 下 O(1) 更新的 Sqrt (3.32ms) 大幅反超 Fenwick (9.37ms, t=42.64)，12/12 校验和全等，诚实判为「部分成立」。

## 验证与复验结果

V3 对齐 run_naive 计时边界并持久化 per-seed 耗时数组后复跑 12 种子实验，12/12 校验和全等，图表视觉复查清晰无重叠。

## V3 独立评审修复记录

响应独立评审建议：统一 run_naive 与 run_workload 的数组拷贝计时边界，在 results.json 中保存 per_seed 原始耗时数组，复跑并视觉复查图表通过。

## 权威参照（≥3）

- [Fenwick, P. M. (1994) A New Data Structure for Cumulative Frequency Tables — Software: Practice and Experience](https://onlinelibrary.wiley.com/doi/abs/10.1002/spe.4380240306)
- [CP-Algorithms: Sqrt Decomposition & Segment Tree](https://cp-algorithms.com/data_structures/sqrt_decomposition.html)
- [Laaksonen, A. (2020) Guide to Competitive Programming (Range Queries), Springer](https://link.springer.com/book/10.1007/978-3-030-39357-1)
