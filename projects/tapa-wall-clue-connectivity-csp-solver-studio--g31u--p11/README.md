# Tapa Wall-Clue & Connectivity CSP Solver Studio

**Batch**: `20261231-g31u` | **Slot**: `P11` | **Category**: `A` | **Stage**: `V3`

## Overview
Backtracking CSP solver and interactive browser puzzle studio for Tapa logic puzzles enforcing cyclic 8-neighbor run clues, no-2×2 black squares, and single 4-connected black wall topology.

## Core Mechanism
Incremental CSP pruning (total count, max contiguous run length, bounded completed-run count, 2×2 ban, optimistic connectivity) paired with a full-validation browser studio.

## Reference Projects & Gap Analysis
- https://github.com/sabo2/pzprjs
- https://github.com/mstang107/noq
- https://github.com/mrwright/z3-puzzle-solvers

**Gap Analysis**: External Z3 solvers require heavyweight native binaries while web players rarely bundle a standalone zero-dependency CSP solver; this studio delivers both a clean Python CSP engine and a self-contained browser verifier.

## Verified V2 Results & Testing
- **Tests**: 2/2 `unittest` + `node --check web/app.js` passed.

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P11` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (1 independent Systems & Interactive QA reviewer (R5)): Added strict clue validation (`0..8`, no mixed `(0, x)`, sum+gaps<=8); strengthened `partial_clue_ok` with max-run and completed-run pruning; upgraded Web UI `checkBoard()` to validate all cyclic clues and 4-connected black wall connectivity.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `web/index.html`
