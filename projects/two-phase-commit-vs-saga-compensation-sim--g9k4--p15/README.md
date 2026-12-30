# Distributed Transaction Simulator: 2PC-Classic vs 2PC-Presumed-Abort vs Saga

- **批次 / 槽位**: `20261230-g9k4` / `P15`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/tx_sim.py`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Deterministic distributed transaction protocol simulator comparing 2PC-Classic, 2PC-Presumed-Abort, and Saga compensation under participant failures, coordinator crashes, and out-of-order cancellation.

## 核心机制

Per-participant prepared_tx_id lock isolation, idempotent abort WAL writes (2PC-PA 1 force vs 2PC-Classic 2 forces), Saga empty-compensation anti-suspension tombstones, and overdraft checks.

## V2–V3 实测结果与验收结论

2PC-PA requires 1 WAL force vs 2PC-Classic 2 forces; coordinator crash leaves 3 participants locked in 2PC while Saga compensates cleanly back to [100, 100, 100] with anti-suspension tombstones (all V2 tests PASS).

## V2 独立对抗评审整改摘要

- Added prepared_tx_id lock isolation and idempotent abort WAL handling.
- Added Saga empty-compensation anti-suspension tombstone, overdraft checks, and input length validation.

## 参考项目与文献

- https://research.ibm.com/publications/transaction-management-in-the-r-distributed-database-management-system
- https://github.com/Raminshiraz/raft-visualizer
- https://github.com/vadiminshakov/committer
- https://docs.temporal.io/design-patterns/saga-pattern
