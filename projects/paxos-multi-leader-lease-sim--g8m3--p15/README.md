# Multi-Paxos & Leader-Lease Consensus Simulator

- **批次 / 槽位**: `20261230-g8m3` / `P15`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/paxos_sim.py`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Discrete-event consensus simulator comparing Basic Paxos dueling proposers, Multi-Paxos Phase-1 amortization, and acceptor-enforced leader leases with safety verification.

## 核心机制

Acceptor-enforced on_prepare lease rejection preventing stale-lease split-brain, non-overlapping grant_leader_lease, monotonic tick enforcement, and append-only decision_history invariant check.

## V2–V3 实测结果与验收结论

dueling_safety_ok=true; Multi-Paxos executes 10 values with phase1_rounds=0, phase2_rounds=10, messages=50; stale-lease split-brain blocked by acceptors.

## V2 独立对抗评审整改摘要

- Fixed CRITICAL stale-lease split-brain by enforcing active lease checks inside acceptor on_prepare.
- Enforced non-overlapping grant_leader_lease, monotonic clock tick, and append-only decision_history safety verification.

## 参考项目与文献

- https://github.com/jivimberg/paxos-playground
- https://github.com/Xinrea/paxos-simulator
- https://github.com/efficient/epaxos
- https://github.com/Alpha-Park/genpark-multi-paxos-distributed-consensus-state-machine-skill
