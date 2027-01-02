# DESIGN.md — Awale / Oware Mancala Minimax Studio (`--g52b--p12`)

## 1. Baseline Audit & Defects
- **Original UI**: Static 2-row brown canvas showing 12 circles with `4` inside—unplayable, no sowing/capture logic, no AI opponent, no scores, and no responsive layout.
- **Core Preservation Contract**: Keep `src/oware_engine.py` and `tests/test_oware.py` untouched; build a complete playable Oware ruleset + Alpha-Beta Minimax opponent in `web/app.js`.

## 2. Three Contrasting Design Directions
1. **West African Carved Teak & Woven Linen Table (Selected)**: Warm daylight woven linen mat (`#f3eadc`), carved oiled teak board (`#3a2314`), recessed dark walnut bowls (`#221309`), ivory cowrie seed beads (`#f7efe0`), and warm brass turn accents (`#b46f18`). Directly honors traditional carved wooden Oware boards.
2. **Dark Neon Arcade**: Glowing circles on dark navy. Generic and disconnected from traditional board-game tactility.
3. **Flat Pastel Grid**: Minimal white boxes with numbers. Loses the physical seed-counting affordance of Mancala.

## 3. Design System Tokens
- **Palette**: Linen `#f3eadc`, Card `#fcf8f1`, Teak `#3a2314`, Bowl `#221309`, Ivory Seed `#f7efe0`, Espresso Ink `#2b1c12`, Brass Accent `#9a5b13`.
- **Typography**: Warm editorial serif (`Georgia, serif`) for title + clean sans controls + `ui-monospace` (`tabular-nums`) for pit counts and capture tallies.
- **Layout**: `1440px` centered carved board with clickable pits & seed beads + compact match telemetry bar; `390px` responsive horizontal board scaling with accessible pit buttons underneath.
