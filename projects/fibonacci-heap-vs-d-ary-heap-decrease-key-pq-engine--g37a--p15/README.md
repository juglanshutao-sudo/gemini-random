# 斐波那契堆与 d-叉堆 Decrease-Key 优先队列双引擎

- **批次 / 槽位**: `20261231-g37a` / `P15`
- **类别**: `G`（探索研发：`False`，真实需求：`False`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/pq_engines.py`

## 项目简介
实现支持 O(1) 均摊 `decrease_key`、级联剪枝（cascading cut）的斐波那契堆与缓存友好索引式 d-叉堆双优先队列引擎，适用于稠密图 Dijkstra 等高频降键场景。

## 核心机制与 V2 整改亮点
维护双向循环根链表与度数表合并，并与句柄化 d-叉堆同接口对齐；V2 修复 `FibonacciHeap.decrease_key` 接受已弹出或跨堆节点导致结构破坏的 P0 漏洞，并拒绝 `NaN` 键值。

## 参照项目与差距分析
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

**差距分析**：Python 标准库 `heapq` 不支持原生句柄式 `decrease_key`；本引擎同时提供理论最优均摊 O(1) 斐波那契堆与工程高频缓存友好的 d-叉堆。

## 独立对抗评审与复验
- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **评审摘要**：R5 发现 `FibonacciHeap.decrease_key` 接受已弹出或外源节点破坏堆不变式（P0）及未拦截 `NaN` 键（P1）。V2 引入句柄归属与存活标记及 `math.isnan` 拦截，单测复验通过。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
