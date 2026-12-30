# Dominosa Domino Exact-Cover CSP Solver & Interactive Studio

**Batch**: `20261231-g26f` | **Slot**: `P11` | **Domain**: `A` | **Category**: `interactive` | **Status**: `V3`

## Overview
MRV exact-cover constraint solver, unique-solution Dominosa puzzle generator, and interactive HTML5 Canvas domino-tiling studio.

## Quick Start & Verification
```bash
# Open web/index.html in a modern browser
node --check web/app.js
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R5 (Systems & Interactive QA)

- Implemented real JS MRV solution-counting uniqueness verifier in web/app.js so 'New Unique Puzzle' genuinely guarantees exactly 1 valid tiling.
- Added core validation for empty/ragged grids, out-of-range cell digits, and negative coordinates in verify_solution(), plus unit tests.

## Verified References
- [Simon Tatham's Portable Puzzle Collection — Dominosa](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/dominosa.html)
- [Berend et al. (ResearchGate) — Dominosa Board and Puzzle Study](https://www.researchgate.net/figure/A-Dominosa-board-and-the-corresponding-puzzle-with-n-5_fig1_282626601)
- [Knuth — TAOCP Vol. 4B Sec. 7.2 Generating All Possibilities (Dominosa)](https://www.informit.com/articles/article.aspx?p=3150366&seqNum=5)
- [CS Stack Exchange — Is Dominosa NP-Hard?](https://cs.stackexchange.com/questions/16850/is-dominosa-np-hard)
