# Eytzinger (BFS) 内存布局 vs 有序二分 / 无分支二分 / 16 路 B-Tree 缓存缺失与延迟 12 种子探索实验

- **项目编号**：`eytzinger-layout-vs-sorted-binary-btree-search-lab--gem106d3--p11`（Batch 106 / `20270102-gem-106d3` / `P11`）
- **类别**：`D` — 探索研发与对照实验
- **入口文件**：`experiment.py`
- **探索研发项目**：是（3 名独立评审）
- **真实需求证据**：否
- **官方实验结论**：`部分成立`
- **当前状态**：`V3 已完成`

## 项目概述

12 种子（N=1023/8191/65535，32KB 8-way LRU L1 缓存模拟器）对照实验：在 N=65,535 下，纯 Python 运行延迟上 Eytzinger（1.2348 μs）显著快于有序二分（1.4841 μs，t=13.764）；但在单元素 64B 缓存行模型中 Eytzinger 与有序二分 L1 缺失几乎持平（缺失降幅 -0.1%，t=-4.14），而 16 路 B-Tree（每节点占 2 缓存行）将 L1 缺失降至 3.292 次/查询（t=171.13）。官方结论：部分成立。

## 基准实验图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：3 名独立评审（A/B/C）指出：`search_btree16` 未追踪祖先节点 `best` 导致边界下界查询语义偏差、16×8B=128B 节点应计 2 条 64B 缓存行而非 1 条，并需增加四路等价性断言。
4. **V3（修复与复验）**：修复 `search_btree16` 祖先候选追踪与 2 条缓存行模型，新增 Eytzinger/有序二分/无分支/B-Tree16 四路全量等价 `assert`，重跑 12 种子实验并更新 benchmark_plot.png（视觉复核清晰无重叠）。

## 权威参照（≥3）

- [Khuong, P.-V. & Morin, P. (2017) — Array Layouts for Comparison-Based Searching (ACM JEA)](https://arxiv.org/abs/1509.05053)
- [Algorithmica — Eytzinger Binary Search](https://en.algorithmica.org/hpc/data-structures/binary-search/)
- [Schlegel, B. et al. (2009) — k-ary Search on Modern Processors (DaMoN)](https://dl.acm.org/doi/10.1145/1565694.1565705)
