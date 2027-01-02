# Sudoku Algorithm X / Dancing Links (DLX) Exact-Cover Studio

- **批次 / 槽位**: `20261230-g9k4` / `P11`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive Sudoku exact-cover studio implementing Knuth's Dancing Links (DLX) with MRV column heuristic, step telemetry, and uniqueness verification.

## 核心机制

Doubly-linked toroidal exact-cover matrix (324 constraints), MRV column selection, honest tri-state uniqueness reporting (null when maxSolutions===1), and strict 81-char grid validation.

## V2–V3 实测结果与验收结论

All V2 DLX Sudoku tests pass including row/column/3x3-box validity, clue preservation, strict input rejection, and honest uniqueness reporting.

## V2 独立对抗评审整改摘要

- Fixed false unique:true reporting when maxSolutions===1 (now returns null unless >=2 solutions searched).
- Enforced strict /^[0-9.]{81}$/ validation rejecting embedded whitespace and added 3x3 box & clue preservation tests.

## 参考项目与文献

- https://arxiv.org/abs/cs/0011047
- https://github.com/nstagman/algx_visualizer
- https://github.com/bluss/dlx
- https://github.com/PseudoFish/Hodoku
