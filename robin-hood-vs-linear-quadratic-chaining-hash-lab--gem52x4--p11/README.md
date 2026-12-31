# Robin Hood 哈希 vs 线性探测、二次探测与拉链法多工况探索实验

- **项目 ID**：`robin-hood-vs-linear-quadratic-chaining-hash-lab--gem52x4--p11`
- **所属批次**：`20261231-gem-52x4`（槽位 `P11`）
- **类别**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **独立评审份数**：3（状态：已完成 V3）
- **官方结论**：`部分成立`

## 项目概述

在容量 4096 三工况 × 12 种子上对比 Robin Hood 哈希、线性探测、三角数二次探测与拉链法。官方结论：部分成立（R1 α=0.90 命中 P99 探测较线性探测降 72.5%，t=-9.678，但与二次探测持平 19.42 vs 19.42；R2 α=0.85 失败查询借 PSL 提前终止 4.22 显著优于线性 21.90 与二次 7.90；但在消除拉链法 +1 偏置后，三工况键值比较次数均弱于拉链法，且 R3 α=0.50 平均命中探测与线性探测等价 1.50 vs 1.50）。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 3 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：采纳三名独立评审意见：修复拉链法查找时多计 1 次桶访问导致的 +1 比较偏置（R3 拉链法回归理论值 1.248 ≈ 1+α/2），并优化图表标签与 y 轴留白，重跑 12 种子并视觉复核 benchmark_plot.png 后确认官方结论「部分成立」。

## 权威参照

- [Celis, Larson & Munro (1985) — Robin Hood Hashing, IEEE FOCS](https://doi.org/10.1109/SFCS.1985.48)
- [Knuth — The Art of Computer Programming, Vol. 3 §6.4 Hashing](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Viola (2005) — Exact Distribution of Individual Displacements in Linear Probing Hashing, ACM TALG](https://doi.org/10.1145/1077464.1077469)
