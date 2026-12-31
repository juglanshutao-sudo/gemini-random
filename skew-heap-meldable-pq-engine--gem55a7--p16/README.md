# Skew Heap 斜堆自调整可合并优先队列引擎

- **项目 ID**：`skew-heap-meldable-pq-engine--gem55a7--p16`
- **批次号**：`20261231-gem-55a7`（槽位 `P16`）
- **分类**：E · 核心算法与数据结构工程实现
- **入口文件**：`skew_heap.py`
- **状态**：已完成（V3，独立评审 1 份）

## 项目摘要

Sleator & Tarjan (1986) 无平衡元数据自调整斜堆（Skew Heap）纯 Python 实现，支持迭代/递归可合并操作 meld、push、pop、peek 与批量构造，通过 3,000 步随机操作差分模糊测试（对比标准库 heapq，0 偏差）及 2,000 节点构建合并/排空微基准（1.60 ms / 1.51 ms）。

## V0–V3 迭代记录

- **V0**：完成历史 864 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 1 名独立只读评审员代码与结果审查。
- **V3**：独立评审员 A 审查通过（PASS），复验 3,000 步模糊差分测试与性能基准全部通过。

## 权威参照（≥ 3 项）

- [Sleator, D. D. & Tarjan, R. E. (1986) — Self-Adjusting Heaps, SIAM Journal on Computing 15(1)](https://doi.org/10.1137/0215004)
- [Okasaki, C. (1998) — Purely Functional Data Structures (Skew Heaps)](https://doi.org/10.1017/CBO9780511530104)
- [Tarjan, R. E. (1985) — Amortized Computational Complexity, SIAM J. Algebraic Discrete Methods 6(2)](https://doi.org/10.1137/0606031)
