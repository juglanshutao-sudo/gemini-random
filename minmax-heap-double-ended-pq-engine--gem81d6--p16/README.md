# Min-Max Heap (Atkinson 1986) 双端优先队列算法引擎

- **项目编号**：`minmax-heap-double-ended-pq-engine--gem81d6--p16`
- **所属批次**：`20270101-gem-81d6`（槽位 `P16`，类别 `B`）
- **主入口**：`minmax_heap.py`
- **独立评审数**：1
- **状态**：已完成

## 项目简介

纯 Python 零依赖 Atkinson et al. (1986) Min-Max Heap 双端优先队列引擎，支持 O(n) 自底向上建堆、O(1) peek_min/peek_max 与 O(log n) push/pop_min/pop_max，通过 3,000 步随机等价性模糊测试与边界用例校验（10k 建堆 5.99ms、10k 双端清空 51.57ms）。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：完成核心功能、规则集或 12 种子基准实验实现与首轮自测。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-A 审阅结论 PASS：最小/最大层深度奇偶判定、祖孙下滤及 3,000 步 fuzz 等价测试与 10k 基准全数通过，边界条件健壮。

## 权威参考资料

- [Atkinson, Sack, Santoro & Strothotte (1986) — Min-Max Heaps and Generalized Priority Queues (CACM)](https://dl.acm.org/doi/10.1145/6617.6621)
- [Wikipedia — Min-max Heap Data Structure](https://en.wikipedia.org/wiki/Min-max_heap)
- [CLRS — Introduction to Algorithms (Heapsort & Priority Queues)](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
