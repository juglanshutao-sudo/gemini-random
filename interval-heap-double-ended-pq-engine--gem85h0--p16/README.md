# 区间堆 (Interval Heap) 双端优先队列引擎与模糊验证器

- **项目编号**：`P16` / `interval-heap-double-ended-pq-engine--gem85h0--p16`
- **所属批次**：`20270101-gem-85h0`（独立工作分支 `batch/20270101-gem-85h0`）
- **类别**：`C`（交互数学/逻辑/数据结构作品）
- **入口文件**：`interval_heap.py`
- **独立评审数**：1

## 简介

零依赖纯 Python 区间堆（Interval Heap）双端优先队列实现，支持 O(1) peek_min/peek_max 与 O(log n) push/pop_min/pop_max，内置 3,000 步随机操作差分模糊测试（对比排序列表真值）与 10,000 次混合操作吞吐基准（实测 12.57 ms）。

## 迭代与复验记录（V0–V3）

- **V0**：完成立项登记、历史零重叠查重与最小原型骨架。
- **V1**：实现完整功能并执行自动化自测 / 12 种子可复现实验。
- **V2**：完成 1 名独立评审审查并定位边界缺陷。
- **V3**：独立评审 Reviewer-A 复核上下界不变量、3,000 步模糊测试与 10k 操作延迟基准，判定 PASS。

## 权威参照

- [van Leeuwen & Wood (1993) — Interval Heaps (The Computer Journal)](https://doi.org/10.1093/comjnl/36.3.209)
- [Sahni, S. — Data Structures, Algorithms, and Applications (Interval Heaps)](https://www.cise.ufl.edu/~sahni/dsaaj/enrich/c13/double.htm)
- [Wikipedia — Double-Ended Priority Queue & Interval Heap](https://en.wikipedia.org/wiki/Double-ended_priority_queue)
