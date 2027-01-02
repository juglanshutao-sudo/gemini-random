# DESIGN.md — Ear-Clipping Polygon Triangulation Inspector (`--g22b--p13`)

## 1. Baseline Audit & Defects
- **Original UI**: 3-line `web/index.html` and 12-line `web/app.js` drawing a single static polygon outline on `#0b1220` with zero triangulation, zero vertex dragging, and zero presets.
- **Core Preservation Contract**: Keep `src/ear_clip.py` and `tests/test_ear_clip.py` untouched; implement an exact client-side ear-clipping triangulator in `web/app.js` for live offline inspection.

## 2. Three Contrasting Design Directions
1. **Graph-Paper Computational Geometry Notebook (Selected)**: Quad-ruled ivory engineering paper (`#fafaf7`), deep graphite ink (`#1e293b`), cobalt polygon edges (`#0369a1`), warm amber clipped-ear triangles (`#d97706`), and emerald/rose convex-vs-reflex vertex markers. Directly reflects computational geometry textbooks and drafting pads.
2. **Dark CAD Wireframe**: Neon cyan lines on black. Generic AI visualizer cliché.
3. **Minimalist White Gallery**: Borderless white canvas without reference grid. Loses coordinate legibility when dragging vertices.

## 3. Design System Tokens
- **Palette**: Paper `#fafaf7`, Sheet `#ffffff`, Grid `#e2e6df`, Ink `#1e293b`, Muted `#475569`, Cobalt `#0369a1`, Amber `#b45309`, Reflex Crimson `#be123c`, Convex Emerald `#047857`.
- **Typography**: Clean technical sans + `ui-monospace` (`tabular-nums`) for signed area, vertex count, and triangle indices.
- **Layout**: `1440px` interactive drafting board + right parameter rail; `390px` stacked vertical layout with touch-draggable vertices.
