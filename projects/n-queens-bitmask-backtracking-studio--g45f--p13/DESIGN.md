# Design System — N-Queens Bitmask Backtracking Studio

## Aesthetic Direction
**Marble & Crimson Chessboard Analyzer**: Crisp architectural stone palette—alabaster page (`#F5F6F8`), marble light squares (`#FFFFFF`), slate stone dark squares (`#CBD3DF`), obsidian ink (`#111827`), royal crimson conflict/queen accent (`#B91C1C`), and emerald valid accent (`#0F6B46`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#F5F6F8`
- `--surface`: `#FFFFFF`
- `--ink`: `#111827` (17.4:1 on `#FFFFFF`)
- `--muted`: `#475569` (7.5:1 on `#FFFFFF`)
- `--crimson`: `#B91C1C` (6.4:1 on `#FFFFFF`, white text 6.4:1)
- `--emerald`: `#0F6B46` (6.5:1 on `#FFFFFF`)

## Layout Architecture
Top control ribbon (N=4..10 selector, Bitmask Solve, Prev/Next Solution, Clear Board) above a centered interactive chessboard with live attack-ray conflict highlighting and a bottom telemetry strip showing total bitmask solutions, nodes explored, and current placement validity.
