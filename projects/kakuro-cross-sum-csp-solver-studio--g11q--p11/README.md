# Kakuro Cross-Sum CSP Solver Studio

- **批次 / 槽位**: `20261230-g11q` / `P11`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive Kakuro cross-sum constraint satisfaction solver using bitmask domain propagation, minimum remaining values (MRV) backtracking, uniqueness certification, and visual HTML table rendering.

## 核心机制

Bitmask run-sum combination pre-filtering, MRV heuristic backtracking with forward peer-pruning, strict grid/run/coordinate validation, consistent unique:false early return, and visual solved grid table in index.html.

## V2–V3 实测结果与验收结论

All V2 Node Kakuro CSP tests PASS including unique 4x4 solution verification, unsolvable unique:false early return, and strict grid/run/duplicate-cell/bounds guards.

## V2 独立对抗评审整改摘要

- Added strict validation for rows/cols>0, non-empty runs, integer in-bounds coordinates, duplicate-cell rejection, and 1<=sum<=45.
- Added unique:false on unsolvable early return and upgraded index.html to render an HTML <table> grid.

## 参考项目与文献

- https://www.semanticscholar.org/paper/The-Computational-Complexity-of-the-Kakuro-Puzzle%2C-Ruepp-Holzer/aba9d2d8d7b540459a688ab2f108199e057e7785
- https://academic.timwylie.com/17CSCI4341/sudoku.pdf
- https://github.com/efsiatras/kakuro-csp-model-solver
- https://github.com/prathamnagpure/Kakuro-Solver
- https://en.wikipedia.org/wiki/Kakuro
