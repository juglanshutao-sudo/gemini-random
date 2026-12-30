# Fillomino Polyomino CSP Solver Studio

- **Batch / Slot**: `20261231-g28q` / `P11`
- **Category**: `A` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `web/index.html`

## Overview
Interactive Fillomino polyomino logic puzzle studio with a backtracking CSP solver featuring reachable-space upper-bound pruning and playable browser board.

## Core Mechanism
BFS connected-component invariant validator, reachable-space upper-bound CSP pruning (eliminating dead branches early), strict rectangular/non-bool validation, and interactive click-to-cycle web UI.

## Key Empirical / Functional Findings
Instantly prunes impossible trapped polyominoes (e.g. 6 in 2x2) and solves 4x4 Fillomino instances cleanly with 100% validated polyomino sizes.

## Reference Projects & Gap Analysis
- https://github.com/tomvbussel/fillomino
- https://github.com/sjnam/go-dcells/blob/main/examples/filomino/filomino.gw
- https://github.com/kyuridenamida/Heyawake

**Gap Analysis**: Compared against CLI-only Fillomino solvers, this project combines a clean Python CSP solver with reachable-space pruning and an interactive visual puzzle board.

## Verification & Independent Review
- **Reviewers**: 1 independent systems & interactive QA reviewer (R5)
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
