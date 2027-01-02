# Kuromasu (Range) Visibility CSP Solver & Interactive Puzzle Studio

- **Batch / Slot**: `20261231-g30t` / `P11`
- **Category**: `A` (Interactive / AI / Systems)
- **Stage**: `V3` (Verified)
- **Entry Point**: `web/index.html`

## Overview

Interactive Kuromasu (Where is Black Cells) logic puzzle studio and Python CSP solver enforcing orthogonal visibility counts, non-adjacent black cells, and single-component white connectivity with MRV backtracking and hint stepping.

## Core Mechanism

Constraint propagation (no-adjacent-black, min/max visibility reachability, articulation/BFS white connectivity), MRV branching solver with uniqueness verification, bounds-checked grid API, and 3-state (UNKNOWN/WHITE/BLACK) interactive board.

## Reference Projects & Gap Analysis

- https://github.com/maciejtutak/kuromasu-solver
- https://github.com/senegrom/GridPuzzle
- https://github.com/trizoza/dles/blob/main/assets/daily-games/DLES.md

**Gap Analysis**: Command-line Kuromasu solvers lack an interactive hint/verification studio, while casual puzzle UIs omit strict CSP propagation and uniqueness checks. This studio delivers both an audited CSP solver and an interactive 3-state canvas UI.

## Key Verified Results

- Solves and verifies built-in 5×5, 7×7, and 9×9 Kuromasu puzzles with full connectivity and no-adjacent-black enforcement.
- **3/3 Python unit tests passing** + `node --check web/app.js` PASS.

## V0–V3 Iteration Summary

- **V0**: Registered slot `P11` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (1 independent systems & interactive QA reviewer (R5)) followed by targeted fixes: Added strict row/col bounds validation on clue placement and visibility queries, and fixed web UI state serialization so `UNKNOWN` cells are no longer silently coerced to `WHITE` during validation.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
