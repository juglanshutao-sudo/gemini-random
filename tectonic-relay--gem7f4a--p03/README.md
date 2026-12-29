# Tectonic Relay (`P03`)

- **Project ID**: `tectonic-relay--gem7f4a--p03`
- **Batch**: `20261230-gem-7f4a` | **Category**: `B` (游戏与互动体验) | **Stage**: `V3` (`已完成`)
- **Entry Point**: `index.html`

## Overview
Turn-based continental plate-shift tactical puzzle game with 10 handcrafted campaign sectors, procedural seeded generator, anchor locks, 40-step undo, BFS power network verifier, and JSON export.

## References (>= 3)
- **Into the Breach (Subset Games)** (https://subsetgames.com/itb.html): Adapted deterministic fault-line shift telegraphs to power-grid routing
- **Mini Metro / Pipe-Flow Puzzles** (https://dinopoloclub.com/games/mini-metro/): Added tectonic row/column shear shifts and tectonic anchors
- **Stephen's Sausage Roll / Sokoban Solvers** (https://www.stephenssausageroll.com/): Added instant undo stack and static min-hop BFS verifier

## V0–V3 Iteration & Independent Review Record
- **V0 → V1**: Built full runnable implementation with automated tests/benchmarks and verified syntax/execution.
- **V2 Independent Review & Fixes**: Fixed Critical plate-shift bug where Geothermal Cores (source) and Beacons (target) drifted off fixed fault positions; restricted movable tiles to relays/empty cells.
- **V3 Verification**: Re-verified all automated tests, scripts, and repository compliance (`validate_repo.py` 0 errors).

## Environment Limitations (Honest Record)
- Headless Chromium visual screenshots are blocked in the non-root sandbox container (`dbus/zygote`), so HTML/JS apps were verified via `node --check`, static audit, and Python parity tests; scientific charts were rendered with `matplotlib` and visually inspected.
