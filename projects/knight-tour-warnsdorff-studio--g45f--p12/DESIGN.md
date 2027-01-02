# Design System — Knight's Tour Warnsdorff Studio

## Aesthetic Direction
**Walnut & Ivory Chess Study**: Warm parlor chess study inspired by heirloom Staunton boards—cream parchment surface (`#F7F3EA`), light maple squares (`#EFE3CA`), roasted walnut squares (`#8C6239`), deep mahogany ink (`#231810`), and burgundy trajectory line (`#8F2430`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#F7F3EA` (Warm Parchment)
- `--surface`: `#FFFDF8` (Ivory Card)
- `--ink`: `#231810` (Espresso Ink — 15.2:1 on `#F7F3EA`)
- `--muted`: `#5E4B3B` (Umber Muted — 7.1:1 on `#FFFDF8`)
- `--accent`: `#8F2430` (Burgundy Knight — 7.5:1 on `#FFFDF8`, white text 7.9:1)
- `--accent-2`: `#1E5B45` (Baize Green — 7.8:1 on `#FFFDF8`)
- `--sq-light`: `#EFE3CA`, `--sq-dark`: `#7E5835` (6.1:1 against `#FFFDF8`)

## Layout Architecture
Asymmetric two-column chess study: centered interactive SVG+grid board stage on the left, compact walnut-accented control folio on the right (board size 5x5–8x8, click any square to start tour, step-through scrubber, Animate/Pause on-demand timer, Closed-Tour detector). Collapses cleanly to single column on 390px mobile.
