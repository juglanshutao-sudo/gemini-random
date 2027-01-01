# 空心堆 (Hollow Heap) O(1) 摊还 Decrease-Key 优先队列引擎

- **项目编号**：`hollow-heap-decreasekey-pq-engine--gem89l4--p16`（Batch `20270101-gem-89l4` / 槽位 `P16`）
- **类别**：F — 高级数据结构与核心算法引擎
- **当前阶段**：`V3`（已完成，独立评审：1 名）
- **入口文件**：`hollow_heap.py`

## 概述
完整实现 Hansen–Kaplan–Tarjan–Zwick (2015) 双父节点 Hollow Heap（空心堆），支持 O(1) 摊还 insert、find_min、meld、decrease_key 及 O(log n) 摊还 delete_min，通过 3,000 步随机差分模糊测试与 6,000 次混合操作微基准（~7.9 ms）。V3 移除未用 heapq 导入、公开 meld(other) 方法、修正微基准标签并补齐空堆/已删除项边界断言。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 1 名独立只读子智能体评审。
- **V3**：根据独立评审意见，移除未使用的 import heapq，暴露公开 meld(other) 接口，将微基准输出标签修正为 bench_6000_ops_ms，并补充空堆 IndexError、已删句柄 ValueError 及非递减 decrease_key 空操作断言。

## 参考资料
- [Hansen, T. D., Kaplan, H., Tarjan, R. E. & Zwick, U. (2017) — Hollow Heaps, ACM Transactions on Algorithms 13(3), Article 42](https://doi.org/10.1145/3093240)
- [Fredman, M. L. & Tarjan, R. E. (1987) — Fibonacci Heaps and Their Uses in Improved Network Optimization Algorithms, JACM 34(3): 596-615](https://doi.org/10.1145/28869.28874)
- [Tarjan, R. E. (1983) — Data Structures and Network Algorithms (SIAM)](https://doi.org/10.1137/1.9781611970265)
