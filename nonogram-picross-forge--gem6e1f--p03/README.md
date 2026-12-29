# Nonogram Picross Forge (`P03`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `B`
- **Entrypoint**: `index.html`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Interactive browser Nonogram (Picross) puzzle game with 3 handcrafted levels (5x5 Heart, 6x6 Spaceship, 7x7 Anchor), auto-derived row/column run-length clues, mark-X mode, and instant clue validation.

## V2 → V3 Independent Review & Hardening
Reviewer A independently ran an exact backtracking solver over all 3 puzzles and proved unique solvability (solutions=1 for 5x5 Heart, 6x6 Spaceship, and 7x7 Anchor); node --check PASS.

## References
- [Nonograms — Puzzle rules and solving techniques (Wikipedia)](https://en.wikipedia.org/wiki/Nonogram)
- [Simon Tatham's Portable Puzzle Collection — Pattern](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/pattern.html)
- [WebPBN — Paint by Numbers Puzzle Database & Uniqueness Checking](https://webpbn.com/)
