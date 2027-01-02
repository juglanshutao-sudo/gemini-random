# Design System — Kakurasu Weighted-Sum CSP Studio

## Aesthetic Direction
**Warm Ledger Graph Sheet**: Tactile Japanese accounting ledger paper (`#FAF7F0`), crisp ruled cell grid, forest-teal shaded squares (`#155E53`), slate ink (`#1C2421`), and terracotta overshoot alerts (`#B43B27`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#FAF7F0` (Ledger Paper)
- `--surface`: `#FFFFFF`
- `--ink`: `#1C2421` (15.8:1 on `#FFFFFF`)
- `--muted`: `#4A5853` (7.3:1 on `#FFFFFF`)
- `--teal`: `#155E53` (7.8:1 on `#FFFFFF`, white text 7.8:1)
- `--ok`: `#166534` (7.1:1 on `#DCFCE7`)
- `--err`: `#B43B27` (6.0:1 on `#FFFFFF`)

## Layout Architecture
Centered Kakurasu ledger matrix with top weight headers (`1..N`), left weight headers (`1..N`), right row-target badges (showing `current / target`), and bottom column-target badges, paired with a compact preset & branch-and-bound CSP solver toolbar.
