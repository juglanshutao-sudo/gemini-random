# DESIGN.md — Nonogram Picross Constraint Studio (`--g7h5--p11`)

## 1. Baseline Audit & Defects
- **Original UI**: Single hardcoded 5×5 HTML table with 1 button and no interactive solving, no clue gutters, and no puzzle switcher.
- **Core Preservation Contract**: Must load `src/nonogram_solver.js` (`solveNonogram`) untouched so `tests/test.js` passes.

## 2. Three Contrasting Design Directions
1. **Nikoli Logic-Magazine Print Grid (Selected)**: Warm cream magazine stock (`#f8f6f0`), charcoal rules (`#1f2421`), slate-blue filled squares (`#1e3a5f`), crisp `×` marks for blanks, and interactive clue headers that dim once a row/column is satisfied.
2. **Dark Neon Matrix**: Glowing blue squares on black. Fatiguing for logic-grid scanning.
3. **Candy Mobile Picross**: Pastel pinks and oversized shadows. Clashes with constraint-propagation solver ergonomics.

## 3. Design System Tokens
- **Palette**: Magazine Paper `#f8f6f0`, Grid `#ffffff`, Rule `#c9c4b8`, Ink `#1f2421`, Muted `#5a615c`, Fill Navy `#1e3a5f`, Satisfied Sage `#2d6a4f`.
- **Typography**: Clean humanist sans + `ui-monospace` (`tabular-nums`) for row/column clue headers.
- **Layout**: `1440px` centered interactive Nonogram board with clue gutters + right puzzle/solver rail; `390px` stacked layout with touch Fill / Mark-X mode switch.
