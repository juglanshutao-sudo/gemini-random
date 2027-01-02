# Blocked Bloom vs Standard Bloom / Cuckoo-4 / Static XOR 过滤器缓存局部性与误判率 12 种子探索实验

- **项目编号**：`blocked-bloom-vs-standard-bloom-xor-cuckoo-filter-lab--gem106d3--p12`（Batch 106 / `20270102-gem-106d3` / `P12`）
- **类别**：`D` — 探索研发与对照实验
- **入口文件**：`experiment.py`
- **探索研发项目**：是（3 名独立评审）
- **真实需求证据**：否
- **官方实验结论**：`成立`
- **当前状态**：`V3 已完成`

## 项目概述

12 种子（N=3,600 键、4,096 负查询，8/10/12 bits/key 内存预算）对照实验：在 10 bits/key 下，512-bit 块对齐 Blocked Bloom 严格将负查询内存访问锁定在 1.00 缓存行，较 Standard Bloom（1.98 行）降低 49.41%（配对 t=149.65, df=11）；同时误判率比为 1.469×（1.14% vs 0.78%，低于 1.6× 阈值；Cuckoo 1.37%、Static XOR 0.38% 但需 3.00 缓存行）。官方结论：成立。

## 基准实验图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：3 名独立评审（A/B/C）指出：零假阴性（0% FN）验证应覆盖全部插入键而非抽样，且需在 `results.json` 中显式记录各过滤器的真实 `actual_bits_per_key` 以便公平对比。
4. **V3（修复与复验）**：升级为全量 `for k in keys:` 0% FN 断言并记录各算法真实 `actual_bits_per_key`，重跑 12 种子实验并复核帕累托前沿图（无重叠）。

## 权威参照（≥3）

- [Putze, F., Sanders, P. & Singler, J. (2009) — Cache-, Hash-, and Space-Efficient Bloom Filters (ACM JEA)](https://dl.acm.org/doi/10.1145/1498698.1594230)
- [Fan, B. et al. (2014) — Cuckoo Filter: Practically Better Than Bloom (CoNEXT)](https://www.cs.cmu.edu/~dga/papers/cuckoo-conext2014.pdf)
- [Graf, T. M. & Lemire, D. (2020) — Xor Filters: Faster and Smaller Than Bloom and Cuckoo Filters (ACM JEA)](https://arxiv.org/abs/1912.08258)
