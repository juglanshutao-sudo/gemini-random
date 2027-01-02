# DESIGN.md — Sokoban Deadlock-Pruning A* Solver Studio (`--g6f4--p11`)

## 1. Baseline Audit & Defects
- **Original UI**: 17-line `index.html` dumping raw `JSON.stringify(res, null, 2)` into a `<pre>` element on `#0f172a`. No visual board, no playable movement, no deadlock overlay, no solver playback, no level switcher.
- **Core Preservation Contract**: Must load `src/sokoban_solver.js` (`parseLevel`, `computeDeadSquares`, `hasFreeze2x2`, `solveSokoban`) unchanged so `tests/test_sokoban_solver.js` remains intact.

## 2. Three Contrasting Design Directions
1. **Daylight Timber & Blueprint Warehouse Dispatch Table (Selected)**: Warm linen/kraft daylight surface (`#f5efe6`), espresso ink (`#2b241d`), recessed timber crate board (`#e7dccb`), terracotta crates (`#c85a32`), moss-green goal docks (`#2d6a4f`), and crimson diagonal-hatched deadlock squares (`#9b2226`). Physically evokes a warehouse floorplan and wooden shipping crates.
2. **Retro Monochrome Handheld**: Olive LCD pixels with chunky 4px borders. Charming for arcade play, but poor legibility for showing deadlock-pruning heatmaps alongside A* node expansion metrics.
3. **Dark Industrial Freight Terminal**: Asphalt gray with hazard-yellow tape accents. Too heavy for extended puzzle solving.

## 3. Design System Tokens
- **Palette**: Linen Ground `#f5efe6`, Paper Surface `#fcf9f4`, Board Floor `#e7dccb`, Timber Wall `#5c4938`, Espresso Ink `#2b241d`, Muted Umber `#6e5d4f`, Terracotta Crate `#c85a32`, Docked Crate `#2d6a4f`, Deadlock Crimson `#9b2226`.
- **Typography**: Humanist sans (`'Avenir Next', 'Segoe UI', system-ui, sans-serif`) for headings/controls; `ui-monospace` (`tabular-nums`) for moves, pushes, and A* node expansions.
- **Layout**: Desktop `1440px` splits into a dominant centered SVG warehouse board on the left and a compact solver/level dispatch rail on the right; `390px` stacks the board above a thumb-friendly D-pad and solver bar.
