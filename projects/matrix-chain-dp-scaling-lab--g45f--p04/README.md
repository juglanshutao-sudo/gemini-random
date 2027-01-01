# 矩阵链乘法 DP 内存访问与贪心启发式误差基准台 (Top-Down Memo vs Diagonal vs Row-Transposed vs Greedy)

- **批次 / 槽位**：`20270101-g45f` / `P04`
- **分类**：`F`（探索研发：`True`，真实需求：`False`）
- **入口**：`src/benchmark.py`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

在链长 n=15..120 与均匀维度 [10,200]、对数偏态维度 [4,2048] 两种工况下，对比迭代式自顶向下记忆化、对角线自底向上 DP、转置辅助行优先 DP 与最大内维贪心启发式的 CPU 性能及多随机样本（M=20）最优性差距。

## 核心机制与 V2 整改结论

V2 彻底移除硬编码 `10**30` 哨兵（改为首切分 `k=i` 初始化，修复大维度 `10**11` 溢出）并将 `mcm_top_down_memo` 改为显式栈迭代消除 `RecursionError`（R1 P1），且将贪心误差评估扩展至 M=20 独立样本输出中位数/IQR/最大值（R2 P0）；实测 n=120 均匀维度下行转置 DP（15.4305 ms）较对角线 DP（17.4828 ms）快 11.7%、较迭代记忆化（66.3098 ms）快 4.30×；贪心仅需 0.1066 ms（快 144.8×），但在对数偏态维度下中位数代价劣化达 +1398.27%（峰值 +7977.74%）。

## V2 基准实验图表

![Benchmark](assets/benchmark.png)

## 真实参照项目与差距分析

- https://github.com/numpy/numpy
- https://github.com/dgasmith/opt_einsum
- https://github.com/pytorch/pytorch

**差距分析**：NumPy `multi_dot` 与 `opt_einsum` 采用 Hu-Shing O(n log n) 算法或张量收缩路径优化；本项目通过可控纯 Python 实验量化了转置表行访问局部性收益，以及在偏态维度下贪心启发式可能导致的数十倍计算量灾难。

## 独立对抗评审与验收

- **评审覆盖**：3 independent reviewers (R1 Algorithm Correctness, R2 Benchmark Methodology, R3 Visualization & Data Integrity)
- **评审与整改摘要**：R1 发现 `10**30` 哨兵在大维度下静默错误与递归深度限制（P1）；R2 指出单种子贪心误差波动剧烈（P0）；R3 指出图内贪心最大值未标明对应 n。V2 全部修复并验证 M=20 统计稳健性。
- **视觉验证状态**：`passed_real_png_visual_inspection`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
