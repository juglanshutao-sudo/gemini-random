# Hitori Nikoli Constraint-Satisfaction Puzzle & Connectivity Lab

- **Project ID**: `hitori-constraint-puzzle-lab--gem13f2--p04`
- **Batch**: `20261230-gem-13f2` (`P04`)
- **Category**: `B` — 博弈与解谜实验室
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `1`

## Overview

Interactive Nikoli Hitori logic puzzle studio enforcing the three global constraints (row/column uniqueness, no orthogonally adjacent shaded cells, and single connected unshaded region) with 3 verified solvable grids and instant constraint highlighting.

## How to Run

Open `index.html` directly in a modern browser (zero build step, 100% offline).

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `index.html` and passed initial syntax/unit tests.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Fixed duplicate-pair double-counting in dupPairs diagnostics and replaced O(N) Array.shift() with an O(1) index head pointer in checkConnected BFS.

## References

- [Nikoli Official Hitori Rules & History](https://www.nikoli.co.jp/en/puzzles/hitori/)
- [Hearn, R. A. & Demaine, E. D. (2009) Games, Puzzles, and Computation — NP-Completeness of Hitori](https://erikdemaine.org/papers/GPC_Book/)
- [Simon Tatham's Portable Puzzle Collection — Singles (Hitori)](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/singles.html)
