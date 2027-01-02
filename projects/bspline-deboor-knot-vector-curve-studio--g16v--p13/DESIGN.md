# Design System — B-Spline Cox–de Boor Knot Vector Studio

## Aesthetic Direction
**CAD Industrial Drafting Table**: Cool drafting blueprint gray (`#EEF2F6`), crisp white CAD viewport (`#FFFFFF`), navy control polygon (`#1E3A5F`), and burnt-orange B-spline curve (`#C2410C`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#EEF2F6`
- `--surface`: `#FFFFFF`
- `--ink`: `#0F172A` (17.8:1 on `#FFFFFF`)
- `--muted`: `#475569` (7.5:1 on `#FFFFFF`)
- `--navy`: `#1E3A5F` (11.5:1 on `#FFFFFF`, white text 11.5:1)
- `--orange`: `#C2410C` (5.2:1 on `#FFFFFF`)

## Layout Architecture
Top CAD control ribbon (Degree $p = 1, 2, 3$, Clamped vs Uniform knot vector, Reset Points) above a stacked dual-canvas workbench: draggable control-point B-spline curve on top, and the exact Cox–de Boor basis functions $N_{i,p}(u)$ with knot vector readout below.
