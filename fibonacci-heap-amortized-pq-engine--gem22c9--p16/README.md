# 斐波那契堆 (Fibonacci Heap) 均摊 O(1) 减键可合并优先队列引擎

- **项目 ID**：`fibonacci-heap-amortized-pq-engine--gem22c9--p16`
- **所属批次**：`20261230-gem-22c9`（槽位 `P16`）
- **分类**：D — 算法数据结构与工程引擎
- **定位与评审**：标准独立研发项目（1 名独立评审）
- **入口文件**：`fibonacci_heap.py`

## 项目简介

纯 Python 双向循环链表斐波那契堆引擎，完整实现均摊 O(1) insert/meld/decrease_key、O(log n) extract_min 与级联剪枝（cascading cut）、泛型键安全 delete 及全不变量校验。

## 运行与验证

运行 `python3 fibonacci_heap.py --self-test` 执行边界回归与 1,500 次随机操作全不变量自测。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2 执行 5,500 次压测验证常规操作通过，同时精准发现 2 个 CRITICAL 缺陷：h.meld(h) 自合并清空整堆；delete(x) 硬编码 float('-inf') 导致元组/字符串键抛 TypeError 并在存在其他 -inf 节点时误删错误节点。
- **V3**：在 meld() 增加 other is self 保护，重构 delete(x) 直接剪枝提升至根表并置 min_node=x 后 extract_min()（完全脱离 float('-inf')，支持任意可比键且杜绝重复 -inf 误删），扩展 --self-test 全量 PASS。

## 权威参照

- [Fredman & Tarjan (1987) — Fibonacci Heaps and Their Uses in Improved Network Optimization Algorithms (JACM 34)](https://dl.acm.org/doi/10.1145/28869.28874)
- [Cormen et al. (CLRS) — Chapter 19: Fibonacci Heaps](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Wikipedia — Fibonacci Heap](https://en.wikipedia.org/wiki/Fibonacci_heap)
