# Design System — Parlor Mahogany & Cream Checkers Studio

## Aesthetic Direction
**Classic Parlor Mahogany & Cream Draughts**: Warm linen ground (`#F6F2EA`), polished mahogany dark squares (`#6E3B2B`), cream light squares (`#F0E4CE`), crimson & ivory crowned draughts discs, and warm amber legal-jump indicators (`#FBBF24`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#F6F2EA`
- `--surface`: `#FFFDF9`
- `--ink`: `#211510` (16.8:1 on `#FFFDF9`)
- `--muted`: `#5C473C` (7.5:1 on `#FFFDF9`)
- `--sq-dark`: `#6E3B2B` (7.8:1 against `#FFFDF9`)
- `--crimson`: `#9F1239` (7.8:1 on `#FFFDF9`, white text 7.8:1)

## Layout Architecture
Centered 8×8 persistent `<button>` draughts board (`role="group"`) implementing forced captures, king promotion (`K`), and alpha-beta Minimax AI, paired with a compact bottom match-status & reset dock.
