# DESIGN.md — Falling-Sand Cellular Automata Alchemy Lab (`--g5e3--p11`)

## 1. Baseline Audit & Defects
- **Original UI**: Tiny 320×240 fixed canvas running one static sand/water drop with zero element brushes, zero pause/clear controls, zero presets, and no particle telemetry.
- **Core Preservation Contract**: Must load `src/sand_engine.js` (`SandWorld`, `EMPTY`, `SAND`, `WATER`, `STONE`, `FIRE`, `STEAM`, `WOOD`) untouched so `tests/test_sand_engine.js` passes.

## 2. Three Contrasting Design Directions
1. **Obsidian Crucible & Copper Instrumentation (Selected)**: Deep volcanic obsidian (`#111214`), forged copper accents (`#c97b42`), crisp pixel-nearest crucible canvas scaled cleanly to responsive containers, and tactile element palette chips.
2. **Bright Lab White**: White background washes out glowing Fire and light Steam particles.
3. **Neon Cyberpunk**: Distracts from natural element tones (ochre sand, cerulean water, ember fire, cedar wood).

## 3. Design System Tokens
- **Palette**: Obsidian `#111214`, Console `#1b1d21`, Border `#2f333a`, Ivory Ink `#f0ede6`, Muted `#a7adb8`, Copper `#d4864a`.
- **Typography**: Clean technical sans + `ui-monospace` (`tabular-nums`) for live particle counts per element.
- **Layout**: `1440px` dominant pixel crucible + right alchemical element rack; `390px` stacked touch-paintable canvas.
