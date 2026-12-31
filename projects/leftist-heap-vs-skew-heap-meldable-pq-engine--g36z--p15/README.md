# Leftist Heap vs Skew Heap 可合并优先队列双引擎

- **批次与槽位**：`20261231-g36z` / `P15`
- **类别**：`G`（探索研发：`False`，真实需求：`False`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`src/heaps.py`

## 项目简介

纯 Python 实现 Leftist Heap（带显式 NPL 零路径长度不变量）与自适应 Skew Heap（无显式秩自调整），支持 O(log n) 合并（meld）、插入、弹出最小元与随机操作序列与 heapq 等价性对拍。

## 核心机制与 V2 整改亮点

V2 将 SkewHeap 与 LeftistHeap 的合并逻辑全面迭代化，彻底消除 1,200+ 节点退化右链引发的 `RecursionError`，并在 `meld()` 中显式校验类型匹配与自合并防环。

## 快速运行与复验

```bash
PYTHONPATH=. python3 -m unittest discover -s tests
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/rapidfuzz/RapidFuzz
- https://github.com/numpy/numpy

**差距分析**：Python 标准库 `heapq` 不支持 O(log n) 堆合并，SortedContainers 偏重 B-树列表；本项目提供带 NPL 不变量验证的 Leftist Heap 与迭代防爆栈 Skew Heap 双实现。

## 真实需求证据

- N/A（探索/基础算法/交互类项目）

## 评审与验收摘要

- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **视觉检查**：`not_applicable_cli_engine`
- **整改结论**：R5 指出跨堆类型 meld() 崩溃及 1,200 节点退化链触发 SkewHeap RecursionError。V2 改写为迭代合并并增加类型/自合并防护，新增 1,500 节点压力单测通过。
