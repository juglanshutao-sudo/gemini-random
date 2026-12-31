# Leftist Heap 左偏树可合并优先队列引擎

- **项目编号**：`leftist-heap-meldable-pq-engine--gem54z6--p16`
- **所属批次**：`20261231-gem-54z6`（槽位 `P16`）
- **分类**：E · 纯核心数据结构与算法引擎
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`1`
- **入口文件**：`leftist_heap.py`

## 项目简介

纯 Python 实现的 Crane (1972) 左偏树可合并最小堆引擎，支持 O(log n) merge/insert/pop_min/meld 与自合并保护，内置递归左偏性质（npl(left)≥npl(right)）与堆序全不变量断言及 3,000 步 heapq 差分模糊测试。

## 验证与复测结果

- python3 leftist_heap.py -> LEFTIST-HEAP PASS: fuzz=3000 steps, build_meld_2000_ms=2.36, drain_2000_ms=3.16。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 1 名独立只读评审员进行源码、边界与统计审计。
- **V3**：独立评审员 A 核验 merge_nodes 左偏交换、npl 维护、自合并保护与 3,000 步差分测试全部 PASS，无缺陷。

## 权威参照

- [Crane, C. A. (1972) — Linear Lists and Priority Queues as Balanced Binary Trees, Stanford PhD Thesis](https://apps.dtic.mil/sti/citations/AD0742859)
- [Knuth, D. E. (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching §5.2.3 (Leftist Trees)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Okasaki, C. (1998) — Purely Functional Data Structures, Cambridge University Press](https://doi.org/10.1017/CBO9780511530104)
