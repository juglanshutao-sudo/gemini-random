# Pentomino Exact-Cover & Knuth Algorithm X / DLX Tiling Studio (HiDPI Canvas + Python)

**Batch**: `20270102-g52b` | **Slot**: `P13` | **Category**: `B` | **Status**: `V3`

## Overview
Interactive 12-pentomino tiling studio supporting 6x10, 5x12, 4x15, and 3x20 rectangles (plus 8x8 with 2x2 center hole) solved via Knuth's Algorithm X / Dancing Links (MRV column selection) with live step/solution browsing and pure-Python exact-cover solver.

## Key Result
Enumerates valid 12-pentomino tilings across all four standard rectangles and 8x8-holed boards using exact-cover MRV backtracking with symmetry-breaking orientation canonicalization.

## Reference Projects & Gap Analysis
- [Donald Knuth (2000) — Dancing Links (DLX)](https://arxiv.org/abs/cs/0011047) — *Gap*: Introduces Algorithm X / DLX; our studio pairs a tested exact-cover Python solver with a HiDPI interactive board visualizer.
- [Solomon Golomb — Polyominoes](https://en.wikipedia.org/wiki/Pentomino) — *Gap*: Mathematical catalog of the 12 free pentominoes; our studio lets users explore tilings across 6x10, 5x12, 4x15, 3x20, and 8x8-hole boards.
- [Gerard's Universal Polyomino Solver](https://www.xs4all.nl/~gp/PolyominoSolver/Polyomino.html) — *Gap*: Legacy desktop solver; our zero-dependency web + Python studio runs offline with clean API validation.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS + node --check PASS
- **Review Summary**: Audited by R5 Studios & Systems QA. V2 added strict bool and <=0 dimension guards across board/solver APIs; unittest and node --check pass. Live Chromium screenshot blocked by sandbox zygote.
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
