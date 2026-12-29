# Sudoku Constraint & MRV Solver Forge (`P03`)

- **Batch**: `20261230-gem-8a3c`
- **Category**: `B`
- **Entrypoint**: `index.html`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Interactive 9x9 Sudoku puzzle forge with 3 uniquely solvable puzzles, bitmask constraint propagation, conflict highlighting, keyboard/pad controls, and Minimum Remaining Values (MRV) backtracking solver.

## V2 → V3 Independent Review & Hardening
Reviewer A independently ran a Python MRV backtracking counter across all 3 puzzles and proved each has exactly 1 unique solution (Level 1: 30 clues, Level 2: 36 clues, Level 3: 21 clues); node --check PASS.

## References
- [Peter Norvig — Solving Every Sudoku Puzzle (Constraint Propagation + Search)](https://norvig.com/sudoku.html)
- [Donald Knuth (2000) Dancing Links (DLX) & Exact Cover](https://arxiv.org/abs/cs/0011047)
- [Russell & Norvig — Artificial Intelligence: A Modern Approach (CSP & MRV Heuristics)](https://aima.cs.berkeley.edu/)
