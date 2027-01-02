# Reed-Solomon GF(2^8) Cauchy Erasure Coding Simulator

- **批次 / 槽位**: `20261230-g10p` / `P16`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/reed_solomon_gf256.py`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Pure-Python GF(2^8) (polynomial 0x11D) systematic Cauchy Reed-Solomon encoder and Gauss-Jordan erasure decoder supporting arbitrary (k, m) with k + m <= 256.

## 核心机制

Log/antilog GF(2^8) arithmetic, systematic Cauchy parity matrix construction, Gauss-Jordan inversion over surviving shards, equal-length shard guards, and exhaustive C(k+m, m) erasure verification.

## V2–V3 实测结果与验收结论

Exhaustive C(6,2)=15 two-shard erasure patterns reconstruct bit-exact payloads; k+m<=256 Cauchy bound and mismatched surviving shard lengths strictly enforced.

## V2 独立对抗评审整改摘要

- Added equal-length guard across surviving shards in rs_reconstruct and verified k+m<=256 Cauchy bound.
- Verified exhaustive C(6,2)=15 erasure reconstruction and error-path unit tests.

## 参考项目与文献

- https://web.eecs.utk.edu/~jplank/plank/papers/CS-96-332.pdf
- https://web.eecs.utk.edu/~jplank/plank/papers/CS-05-569.pdf
- https://github.com/klauspost/reedsolomon
- https://github.com/Backblaze/JavaReedSolomon
- https://github.com/tomerfiliba-org/reedsolomon
