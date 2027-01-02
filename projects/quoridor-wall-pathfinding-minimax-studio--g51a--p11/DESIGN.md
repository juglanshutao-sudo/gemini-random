# DESIGN.md — Quoridor Wall-Pathfinding Minimax Studio (`--g51a--p11`)

## 1. Baseline Audit & Defects
- **Original UI**: Static dark 9×9 grid with two dots (`[8,4]` and `[0,4]`)—no movement, no wall placement, no BFS path validation, and no AI opponent.
- **Core Preservation Contract**: Keep `src/quoridor_engine.py` and `tests/test_quoridor.py` untouched; build a complete playable 9×9 Quoridor board with BFS no-entrapment wall checks and greedy/lookahead AI in `web/app.js`.

## 2. Three Contrasting Design Directions
1. **Scandinavian Birch & Walnut Strategy Board (Selected)**: Warm Scandinavian birch board (`#ede3d2`), dark walnut groove grid (`#3b2f26`), cobalt vs crimson wooden pawns (`#1d4ed8` / `#b91c1c`), cedar fences (`#8c4a1c`), and subtle BFS shortest-path indicator. Matches Gigamic's classic wooden Quoridor board.
2. **Dark Sci-Fi Laser Grid**: Glowing walls on black. Overused and harder to read wall intersections.
3. **Minimalist Gray Matrix**: Flat gray squares with no wood warmth.

## 3. Design System Tokens
- **Palette**: Warm Alabaster `#f6f3ed`, Birch Board `#ede3d2`, Groove `#3b2f26`, Ink `#221d18`, Cobalt P1 `#1d4ed8`, Crimson P2 `#b91c1c`, Cedar Wall `#8c4a1c`.
- **Typography**: Clean geometric sans + `ui-monospace` (`tabular-nums`) for remaining walls and BFS shortest-path distance.
- **Layout**: `1440px` centered wooden board + compact mode/status rail; `390px` stacked layout with clear Move / Horizontal Wall / Vertical Wall buttons.
