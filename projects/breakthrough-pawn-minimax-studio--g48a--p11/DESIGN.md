# Design System — Breakthrough Pawn Minimax Studio

## Aesthetic Direction
**Nordic Birch & Ebony Strategy Board**: Pale birch wood surface (`#F4EFE6`), roasted oak dark squares (`#7C5A3C`), crisp ivory & ebony pawn discs, and pine-green legal target highlights (`#1B5E42`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#F4EFE6`
- `--surface`: `#FFFDF9`
- `--ink`: `#1E1813` (16.4:1 on `#FFFDF9`)
- `--muted`: `#594A3E` (7.4:1 on `#FFFDF9`)
- `--sq-light`: `#EFE5D3`, `--sq-dark`: `#7C5A3C` (6.2:1 vs `#FFFDF9`)
- `--pine`: `#1B5E42` (7.5:1 on `#FFFDF9`)

## Layout Architecture
Centered 8×8 persistent `<button>` Breakthrough board (`role="group"`) with click-to-select pawn and forward/diagonal legal move indicators, paired with a compact bottom control dock (New Match, Undo, AI Depth 2/3) and live material counter.
