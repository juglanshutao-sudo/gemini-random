# DESIGN.md — Sudoku DLX Exact Cover Studio (`--g9k4--p11`)

## 1. Baseline Audit & Defects
- **Original UI**: 12-line `index.html` dumping `JSON.stringify(res, null, 2)` into a `<pre>` block on `#111827`. No playable 9×9 grid, no keyboard/touch input, no conflict highlighting, no preset selector, no DLX telemetry.
- **Core Preservation Contract**: Must import and call `solveSudokuDLX` from `src/dlx_sudoku.js` verbatim so `tests/test_dlx.mjs` stays 100% green.

## 2. Three Contrasting Design Directions
1. **Japanese Editorial Ink & Vermilion Stamp Folio (Selected)**: Warm washi paper (`#faf7f0`), sumi ink (`#1c1917`), vermilion seal red (`#b91c1c`) for conflicts and active focus accents, deep indigo (`#1d4ed8`) for solved/entered digits vs solid sumi black for givens, and crisp traditional 3×3 grid weights. Pays homage to Nikoli's print Sudoku heritage.
2. **Dark Matrix Terminal**: Glowing green exact-cover bit-matrix over black. Overly noisy and harder to read numerals.
3. **Pastel Mobile Game**: Rounded bubbly buttons with candy gradients. Clashes with Knuth's Algorithm X precision.

## 3. Design System Tokens
- **Palette**: Washi Ground `#faf7f0`, Paper Card `#fffdf8`, Sumi Ink `#1c1917`, Stone Muted `#57534e`, Rule Hairline `#d6cfc2`, Subgrid Ink `#1c1917`, Indigo Entry `#1d4ed8`, Vermilion Seal `#b91c1c`, Soft Peer Tint `#f0eadc`.
- **Typography**: Editorial serif (`'Iowan Old Style', Georgia, serif`) for the title; clean sans with `font-variant-numeric: tabular-nums` for grid cells and DLX node telemetry.
- **Layout**: `1440px` balanced folio (56% square 9×9 board / 44% puzzle rail & number pad); `390px` responsive stack with full-width 9×9 board and single-row touch keypad.
