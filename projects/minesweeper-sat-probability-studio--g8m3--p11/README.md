# Minesweeper Exact Constraint & Probability Studio

- **批次 / 槽位**: `20261230-g8m3` / `P11`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive Minesweeper solver computing exact cell mine probabilities via connected-component backtracking coupled with global total-mine DP convolution and binomial non-frontier weighting.

## 核心机制

Connected-component exact enumeration, cross-component DP convolution conditioned on totalMines, exact binomial non-frontier probabilities, and maxCompVars=20/empty-board guards.

## V2–V3 实测结果与验收结论

All Node ESM solver tests pass including cross-component global mine conservation and non-frontier binomial probabilities.

## V2 独立对抗评审整改摘要

- Implemented global totalMines cross-component DP convolution and exact binomial non-frontier probabilities.
- Added maxCompVars=20 complexity guard and empty-board guard.

## 参考项目与文献

- https://github.com/aijobclub/minesweeper-solver
- https://github.com/DavidNHill/Minesweeper
- https://github.com/Josef37/minesweeper
- https://github.com/kkew3/sat-minesweeper
