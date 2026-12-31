# Yajilin Arrow-Clue & Single-Loop CSP Solver Studio

- **Batch / Slot**: `20261231-g32v` / `P11`
- **Category**: `A` (Interactive / Systems / AI)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `web/index.html`

## Overview
Interactive HTML5 Canvas Yajilin logic puzzle studio and Python backtracking CSP solver supporting directional arrow clues, non-adjacent shaded cells, single-loop validation, live red constraint violations, and auto-solve.

## Core Mechanism
Two-phase CSP engine combining arrow-clue shaded-cell propagation (no orthogonal shaded neighbors) with Warnsdorff-ordered Hamiltonian cycle search over unshaded cells, paired with an interactive Canvas puzzle editor/player.

## Reference Projects & Gap Analysis
- https://github.com/robx/pzprjs
- https://github.com/SmilingWayne/puzzlekit-dataset
- https://github.com/sabo2/pzprjs

**Gap Analysis**: Existing web puzzle players (pzprjs) focus on manual play without an embedded solver explaining arrow-clue propagation and Hamiltonian loop backtracking. This studio delivers both playable interactive boards with real-time violation highlights and a verified CSP solver.

## V2 Remediation Highlights
Fixed OOB/empty-loop validator edge cases in Python CSP engine, added JS BFS connectivity + Warnsdorff loop heuristic, and added live red visual feedback for adjacent shaded cells and clue mismatches.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
