# Design System — Chomp Combinatorial Game Studio

## Aesthetic Direction
**Artisanal Dark Chocolate & Cream Bar**: Warm vanilla cream stationery (`#FBF6EE`), beveled dark cacao tiles (`#4A2C20`), gold foil wrapper border (`#A6742C`), and chili-red poison square (`#A91D22`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#FBF6EE` (Vanilla Cream)
- `--surface`: `#FFFFFF`
- `--ink`: `#2A1810` (Dark Cacao — 16.0:1 on `#FFFFFF`)
- `--muted`: `#63483B` (Roasted Cocoa — 7.2:1 on `#FFFFFF`)
- `--cacao`: `#4A2C20` (White text 12.1:1)
- `--poison`: `#A91D22` (White text 7.1:1)
- `--win`: `#1A633E` (Mint Leaf — 7.2:1 on `#FFFFFF`)

## Layout Architecture
Centered artisanal chocolate bar stage with hover preview of the upper-right rectangle to be bitten, flanked by a clean top bar (bar size 4×6 / 5×7 / 4×4, Undo, New Bar) and a compact bottom game-theory readout displaying exact memoized P-position / N-position evaluation.
