# Distributed Clocks Simulator: Lamport vs Vector Clock vs HLC

- **批次 / 槽位**: `20261230-g10p` / `P15`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/clocks_sim.py`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Discrete distributed-event simulator comparing Lamport clocks, Vector Clocks, and Hybrid Logical Clocks (HLC) on concurrent conflict recall, false causal ordering, and bounded physical-time drift.

## 核心机制

Arbitrary n_nodes >= 2 cluster simulation, true per-event physical-time HLC drift tracking, strict VectorClock length mismatch ValueError guard, and exact concurrent-pair vs false-order accounting.

## V2–V3 实测结果与验收结论

Across 21 true concurrent event pairs: Vector Clock recall=1.000 (0 false orders), Lamport incurs 14 false-order pairs, and HLC max drift from true per-event physical time is bounded at 23ms. All tests pass.

## V2 独立对抗评审整改摘要

- Fixed hlc_max_drift_from_pt to measure against true per-event physical time (23ms) rather than global max.
- Raised ValueError on mismatched VectorClock lengths and generalized simulation to arbitrary n_nodes >= 2.

## 参考项目与文献

- https://lamport.azurewebsites.net/pubs/time-clocks.pdf
- https://vs.inf.ethz.ch/publ/papers/VirtTimeGlobStates.pdf
- https://cse.buffalo.edu/tech-reports/2014-04.pdf
- https://github.com/cockroachdb/cockroach/blob/master/docs/design.md
