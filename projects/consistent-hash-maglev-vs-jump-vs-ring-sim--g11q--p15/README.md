# Consistent Hashing Simulator: Virtual-Node Ring vs Jump Consistent Hash vs Google Maglev LUT

- **批次 / 槽位**: `20261230-g11q` / `P15`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/consistent_hash.py`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Distributed load-balancing consistent hashing simulator comparing Virtual-Node Ring, Lamping-Veach Jump Consistent Hash, and Google Maglev LUT on load balance CV and backend-removal churn rate.

## 核心机制

BLAKE2b 64-bit hashing, prime-enforced Maglev permutation LUT (preventing composite-M infinite loops), duplicate-hash-safe Virtual-Node Ring, and O(ln N) Jump Consistent Hash.

## V2–V3 实测结果与验收结论

16 backends -> 15 backends (20,000 keys, ideal churn=0.0625): Maglev(65537) load_cv=0.0311 / churn=0.0675, JumpConsistentHash load_cv=0.0329 / churn=0.0624, VirtualNodeRing(100) load_cv=0.1140 / churn=0.0576; all V2 unit tests PASS.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER infinite loop on composite table_size in MaglevHash by enforcing primality via _is_prime(table_size).
- Added vnodes>=1 guard and duplicate ring hash skip in VirtualNodeRing plus expanded unit tests.

## 参考项目与文献

- https://www.cs.princeton.edu/courses/archive/fall09/cos518/papers/chash.pdf
- https://arxiv.org/abs/1406.2294
- https://www.usenix.org/conference/nsdi16/technical-sessions/presentation/eisenbud
- https://files.usenix.org/s3fs-public/cdn/nsdi16-paper-eisenbud.pdf
