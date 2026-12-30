# Kakuro Cross-Sums Puzzle & Bitmask Backtracking Solver (`P04`)

- **Project ID**: `kakuro-cross-sum-solver--gem10a8--p04`
- **Batch**: `20261230-gem-10a8` | **Category**: `B` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html`
- **Independent Reviews**: `1`
## Overview
Interactive Kakuro (Cross-Sums) puzzle board with two mathematically verified unique-solution grids (4x4 7-cell and 5x5 10-cell) and a bitmask-pruned DFS solver.

## V2 Independent Review -> V3 Fixes
CRITICAL V2 fix: independent audit proved both V1 puzzles had 0 solutions; replaced with Python-verified unique-solution (solutions == 1) 4x4 and 5x5 puzzles and corrected cell count labels.

## Authoritative References
- [Seta (2002) The Complexity of Puzzles: Kakuro is NP-Complete](https://www.cs.princeton.edu/courses/archive/fall06/cos402/papers/kakuro-np.pdf)
- [Simonis (2005) Sudoku and Kakuro as Constraint Problems, CP Workshop](https://www.cs.ucc.ie/~osullb/pubs/cp05-sudoku.pdf)
- [Knuth (2000) Dancing Links (Exact Cover), arXiv:cs/0011047](https://arxiv.org/abs/cs/0011047)
