# Lights Out GF(2) Gaussian Elimination & Nullspace Studio

- **批次 / 槽位**: `20261230-g10p` / `P11`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive Lights Out puzzle and linear-algebra solver computing exact GF(2) RREF, rank, nullspace basis, and minimum-weight solutions for arbitrary rectangular M x N boards.

## 核心机制

Exact GF(2) Gaussian elimination with nullspace enumeration (exactMinWeight flag when nullity <= 16), strict applyMoves length validation, and rectangular/unsolvable board support (e.g. 5x5 rank=23, nullity=2, minWeight=15).

## V2–V3 实测结果与验收结论

All Node ESM GF(2) solver tests pass: 5x5 all-lit board yields rank=23, nullity=2, exact minWeight=15; non-square 2x3 boards and unsolvable 5x5 states verified.

## V2 独立对抗评审整改摘要

- Added package.json ESM manifest, strict applyMoves length guards, and exactMinWeight metadata flag.
- Added regression tests for non-square 2x3 boards and unsolvable 5x5 configurations.

## 参考项目与文献

- https://www.tandfonline.com/doi/abs/10.1080/0025570X.1998.11996658
- https://www.jaapsch.net/puzzles/lights.htm
- https://github.com/pmneila/Lights-Out
- https://github.com/TheLouisMahdi/lights-out-gf2-solver
