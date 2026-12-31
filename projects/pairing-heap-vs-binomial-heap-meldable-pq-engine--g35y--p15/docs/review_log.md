# V0–V3 迭代与对抗评审记录 — P15 (pairing-heap-vs-binomial-heap-meldable-pq-engine--g35y--p15)

## 1. 参照项目调研与差距分析
- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/rapidfuzz/RapidFuzz
- https://github.com/scipy/scipy

- **差距分析**：相较 Python 标准库 heapq 缺失 O(1) meld 与句柄 decrease_key，本项目对称实现两种经典可合并堆并内置严格指针/度序列不变量审计器。

## 2. 独立对抗评审覆盖
- **评审配置**：1 independent QA reviewer (R5 Systems/Interactive QA)
- **视觉/界面验证**：`not_applicable_python_engine`

## 3. 评审缺陷与 V2 整改闭环
- R5 (QA, P1): 为 BinomialHeap 补全 verify_invariants() 与 decrease_key()；强化 PairingHeap prev 双向链接、环路及游离节点检测。

## 4. V3 最终复验结论
- **实测结果**：PairingHeap & BinomialHeap full push/pop/meld/decrease_key + strict verify_invariants() unittest PASS.
- **自动化测试**：`unittest` 全部通过（`tests_passed: true`）。
- **交付状态**：`V3` / `completed_local_pending_remote_push`（因沙箱无 GitHub PAT，随完整多分支归档交付）。
