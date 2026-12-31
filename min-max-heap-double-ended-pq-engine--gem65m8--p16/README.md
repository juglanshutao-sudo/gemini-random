# Min-Max Heap (Atkinson 1986) 零依赖双端优先队列引擎

- **项目编号**：`min-max-heap-double-ended-pq-engine--gem65m8--p16`
- **所属批次**：`20261231-gem-65m8`（槽位 `P16`）
- **类别**：E · 零依赖高性能数据结构与算法引擎
- **入口文件**：`minmax_heap.py`
- **独立评审数**：1

## 项目简介

基于 Atkinson et al. (CACM 1986) 经典论文的零依赖 Python Min-Max Heap 双端优先队列实现，支持 O(n) Floyd 线性建堆、O(1) peek_min/peek_max、O(log n) push/pop_min/pop_max 及全堆不变量自检，经 3,500 步随机操作差分模糊测试与 5,000 元素基准实测验证（建堆 1.54 ms、排空 21.27 ms）。

## 实测验证结果

3,500 步随机操作差分模糊测试 0 错误；5,000 元素 O(n) 建堆 1.54 ms，双端交替排空 21.27 ms。

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：核验 min/max 层级奇偶位判定（bit_length）、孙子节点下滤与父节点交换不变量，3,500 步对照参考堆模糊测试零误差通过。
- **V3**：复跑 python3 minmax_heap.py --self-test 通过（fuzz=3500 steps, build_5k_ms=1.54, drain_5k_ms=21.27），完善 README 接口文档。

## 参考资料

- [Atkinson, M. D., Sack, J.-R., Santoro, N. & Strothotte, T. (1986) — Min-Max Heaps and Generalized Priority Queues, Communications of the ACM 29(10), 996–1000](https://doi.org/10.1145/6617.6621)
- [Brass, P. (2008) — Advanced Data Structures, Cambridge University Press](https://doi.org/10.1017/CBO9780511800191)
- [Knuth, D. E. (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching, 2nd Ed., Addison-Wesley](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
