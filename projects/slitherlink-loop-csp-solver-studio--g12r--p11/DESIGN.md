# DESIGN.md — Slitherlink Loop CSP Solver Studio (`--g12r--p11`)

## 1. Baseline Audit & Defects
- **Original UI**: Single static SVG + 1 Solve button on `#0f172a` with no interactive edge toggling, no puzzle library, and no responsive layout.
- **Core Preservation Contract**: Must import and call `solveSlitherlink`, `renderSlitherlinkSVG`, and `SAMPLE_PUZZLE` from `src/slitherlink.js` verbatim so `tests/test_slitherlink.mjs` passes.

## 2. Three Contrasting Design Directions
1. **Architectural Ink & Sage Loop Studio (Selected)**: Cool mineral off-white (`#f4f7f5`), deep forest charcoal (`#17211c`), emerald-teal verified loop strokes (`#0f766e`), and warm amber violation indicators (`#b45309`). Crisp precision tailored to topological loop constraints.
2. **Dark Neon Circuit**: Glowing green traces on black. Generic AI cliché.
3. **Chalkboard Slate**: White chalk lines. Lower contrast on subtle clue numbers.

## 3. Design System Tokens
- **Palette**: Mineral Ground `#f4f7f5`, Sheet `#ffffff`, Rule `#ced9d3`, Forest Ink `#17211c`, Muted `#4b5e54`, Teal Loop `#0f766e`, Alert Amber `#b45309`.
- **Typography**: Clean technical sans + `ui-monospace` (`tabular-nums`) for CSP nodes, fixpoint propagations, and latency.
- **Layout**: `1440px` dominant interactive loop canvas + puzzle/telemetry rail; `390px` stacked responsive view.
