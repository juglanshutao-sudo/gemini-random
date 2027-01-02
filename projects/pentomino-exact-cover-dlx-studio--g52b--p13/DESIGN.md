# DESIGN.md — 12-Pentomino Exact-Cover DLX Studio (`--g52b--p13`)

## 1. Baseline Audit & Defects
- **Original UI**: `web/index.html` + `web/app.js` only painted an empty dark 6×10 canvas grid with zero pentomino pieces, zero solver controls, zero board-dimension options, and zero interaction.
- **Core Preservation Contract**: Keep `src/pentomino_dlx.py` and `tests/test_pentomino.py` 100% intact and passing; bring real client-side Knuth Algorithm X (MRV) solving directly into `web/app.js` so the standalone browser UI works offline.

## 2. Three Contrasting Design Directions
1. **Mid-Century Bauhaus Wooden Marquetry Puzzle Board (Selected)**: Deep walnut table surface (`#1e1b18`) framing a warm maple-bordered puzzle tray (`#efe6d5`) with 12 matte Bauhaus mineral pigments (ochre, ultramarine, terracotta, sage, slate, coral, mustard, teal, plum, sienna, cobalt, olive) and crisp beveled tile joints. Celebrates physical wooden polyomino puzzles.
2. **Graph-Paper Math Notebook**: Blue grid lines with flat primary fills. Too sparse and lacks tactile piece separation.
3. **Neon Arcade Block Drop**: Glowing cyan/magenta tiles on pure black. Generic AI-game cliche.

## 3. Design System Tokens
- **Palette**: Walnut Table `#1e1b18`, Panel Surface `#27231f`, Maple Frame `#d8c5a3`, Tray Base `#efe6d5`, Warm Cream Ink `#f5efe2`, Muted Sand `#b8ad9d`, Brass Accent `#d49b38`.
- **Typography**: Clean geometric sans (`'Avenir Next', 'Segoe UI', system-ui, sans-serif`) + `ui-monospace` (`tabular-nums`) for solution index, solve time, and piece codes (`F`–`Z`).
- **Layout**: `1440px` studio board + 12-piece interactive marquetry tray; `390px` stacked responsive canvas with touch-friendly board size switcher (`6×10`, `5×12`, `4×15`, `3×20`).
