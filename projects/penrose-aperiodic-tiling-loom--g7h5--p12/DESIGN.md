# DESIGN.md — Penrose Aperiodic Tiling Loom (`--g7h5--p12`)

## 1. Baseline Audit & Defects
- **Original UI**: Hardcoded 5-iteration static SVG on `#0f172a` with no deflation depth slider, no palette options, no φ-convergence inspector, and no SVG download.
- **Core Preservation Contract**: Must load `src/penrose_core.js` (`PHI`, `generatePenrose`) verbatim so `tests/test.js` passes untouched.

## 2. Three Contrasting Design Directions
1. **Lapis & Terracotta Girih Mosaic Atelier (Selected)**: Deep lapis midnight (`#0e1b2c`), warm terracotta (`#c9643b`) acute golden gnomons, sunlit ochre (`#e0a94f`) obtuse triangles, and ivory mortar seams (`#f7f3e8`), paired with a live golden-ratio convergence ledger.
2. **Blueprint Vector Lines**: Monochrome blue wireframes. Loses the vivid two-tile duality of Penrose P3 rhombi.
3. **Pastel Wallpaper**: Soft gradients. Weak contrast for small deflation tiles at depth 6.

## 3. Design System Tokens
- **Palette**: Lapis Ground `#0e1b2c`, Panel `#15253a`, Border `#293f5c`, Ivory Ink `#f5f0e4`, Muted `#b4c2d4`, Terracotta `#c9643b`, Ochre `#e0a94f`.
- **Typography**: Editorial serif (`Georgia, serif`) title + `ui-monospace` (`tabular-nums`) for `Acute / Obtuse → φ` ratio tracking.
- **Layout**: `1440px` dominant radial mosaic stage + convergence rail; `390px` responsive stack.
