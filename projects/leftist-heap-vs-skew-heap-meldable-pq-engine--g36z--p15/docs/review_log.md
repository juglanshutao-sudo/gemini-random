# 迭代与对抗评审记录 — P15 (leftist-heap-vs-skew-heap-meldable-pq-engine--g36z--p15)

## 1. 参照项目（>=3 真实链接）与差距分析

- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/rapidfuzz/RapidFuzz
- https://github.com/numpy/numpy

**差距分析**：Python 标准库 `heapq` 不支持 O(log n) 堆合并，SortedContainers 偏重 B-树列表；本项目提供带 NPL 不变量验证的 Leftist Heap 与迭代防爆栈 Skew Heap 双实现。

## 2. 独立对抗评审记录（V1 → V2 整改）

- **评审配置**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- R5 (Interactive/Systems QA): 修复不同堆类实例间调用 `meld()` 导致属性缺失崩溃的 P0 问题（显式抛出 `TypeError` 并禁止自合并）；将 `SkewHeap` 合并改写为显式栈迭代实现，通过 1,500 节点顺序插入压力测试无 `RecursionError`。

## 3. V2/V3 自动化测试与视觉复验结果

- **单元测试**：`python3 -m unittest discover -s tests` 全部通过（`tests_passed: true`）。
- **视觉检查**：`not_applicable_cli_engine`。
- **远端同步状态**：`completed_local_pending_remote_push`（当前沙箱无 GitHub PAT，完整多分支 Git 历史通过归档包与一键推送命令交付）。
