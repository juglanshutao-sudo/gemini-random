# 独立对抗评审与 V0–V3 迭代日志 (P15)

- **项目**: `fibonacci-heap-vs-d-ary-heap-decrease-key-pq-engine--g37a--p15`
- **批次**: `20261231-g37a`
- **评审覆盖**: 1 independent adversarial reviewer (R5 Interactive/Systems QA)

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

- **差距分析**: Python 标准库 `heapq` 不支持原生句柄式 `decrease_key`；本引擎同时提供理论最优均摊 O(1) 斐波那契堆与工程高频缓存友好的 d-叉堆。

## 2. 独立对抗评审发现与 V2 整改闭环
- **核心发现与修复**: R5 发现 `FibonacciHeap.decrease_key` 接受已弹出或外源节点破坏堆不变式（P0）及未拦截 `NaN` 键（P1）。V2 引入句柄归属与存活标记及 `math.isnan` 拦截，单测复验通过。
- **核心实现更新**: 维护双向循环根链表与度数表合并，并与句柄化 d-叉堆同接口对齐；V2 修复 `FibonacciHeap.decrease_key` 接受已弹出或跨堆节点导致结构破坏的 P0 漏洞，并拒绝 `NaN` 键值。

## 3. V3 验收核验
- **单元测试**: `PASS`
- **视觉/运行核验**: `not_applicable_python_engine`
- **交付状态**: `completed_local_pending_remote_push`（受沙箱无 GitHub PAT 限制，完整多分支本地仓库已打包交付）
