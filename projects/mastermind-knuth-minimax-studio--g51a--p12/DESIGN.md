# DESIGN.md — Mastermind Knuth 5-Guess Minimax Studio (`--g51a--p12`)

## 1. Baseline Audit & Defects
- **Original UI**: Static 6 colored dots on `#0f172a`—completely unplayable, no guess board, no feedback pegs, and no Knuth 5-guess solver.
- **Core Preservation Contract**: Keep `src/mastermind_engine.py` and `tests/test_mastermind.py` untouched; implement full interactive Mastermind play AND a real live Knuth 5-guess Minimax solver in `web/app.js`.

## 2. Three Contrasting Design Directions
1. **Mid-Century Brass & Bakelite Codebreaker Console (Selected)**: Deep espresso bakelite (`#1b1817`), brushed pewter trays (`#2a2523`), 6 accessible enamel pegs labeled `1–6` for colorblind clarity, and crisp crimson exact-match and white color-only feedback pins.
2. **Bright Toy Plastic Board**: Primary red/yellow plastic look. Low sophistication for Knuth's minimax algorithm.
3. **Plain Text Terminal**: ASCII peg codes. Loses the tactile joy of Mastermind.

## 3. Design System Tokens
- **Palette**: Bakelite `#1b1817`, Tray `#2a2523`, Line `#443c38`, Ivory Ink `#f5efe6`, Muted `#bfb4a8`, Brass Accent `#d49b38`.
- **Typography**: Clean geometric sans + `ui-monospace` (`tabular-nums`) for remaining candidate space (`1296 → 1`).
- **Layout**: `1440px` decoding board + peg picker & Knuth Auto-Solve rail; `390px` stacked responsive console.
