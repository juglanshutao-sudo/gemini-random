# Radix Heap 单调优先队列内核与 Dijkstra 最短路对比引擎

- **项目编号**：`radix-heap-monotone-pq-engine--gem62h5--p16`（批次 `20261231-gem-62h5` · 槽位 `P16`）
- **分类**：E · 算法数据结构与高性能内核引擎
- **入口文件**：`radix_heap.py`
- **探索研发**：否 ｜ **真实需求证据**：否 ｜ **独立评审数**：1

## 项目摘要

纯 Python 实现 Ahuja–Mehlhorn–Orlin–Tarjan 单调整数桶优先队列（RadixHeap），利用 bit_length() 分桶实现 O(1) 均摊插入与 O(log C) 均摊弹出，内置单调性断言保护。3,000 步随机模糊测试与 400 节点 / 2,400 边非负权图 Dijkstra 最短路结果与 heapq 逐元素一致；10,000 次操作纯 Python 基准实测 RadixHeap=18.01ms vs C 扩展 heapq=3.96ms（诚实呈现解释器常量差异）。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS_WITH_MINOR：完整复核 3,000 步模糊测试、400 节点 Dijkstra 精确一致性与单调违例 ValueError 保护，确认纯 Python vs C 扩展 heapq 性能数据诚实透明。
- **V3**：归档元数据与文档并通过全仓合规校验。

## 权威参照

- [Ahuja, R. K., Mehlhorn, K., Orlin, J., & Tarjan, R. E. (1990) — Faster algorithms for the shortest path problem, JACM 37(2):213–223](https://dl.acm.org/doi/10.1145/77600.77615)
- [Cherkassky, B. V., Goldberg, A. V., & Silverstein, C. (1999) — Buckets, Heaps, Lists, and Monotone Priority Queues, SIAM J. Comput. 28(4):1326–1346](https://epubs.siam.org/doi/10.1137/S0097539796313490)
- [Python Standard Library Documentation — heapq (C-accelerated binary heap)](https://docs.python.org/3/library/heapq.html)
