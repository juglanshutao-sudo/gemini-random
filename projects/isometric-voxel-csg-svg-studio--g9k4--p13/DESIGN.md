# DESIGN.md — Isometric Voxel CSG SVG Studio (`--g9k4--p13`)

## 1. Baseline Audit & Defects
- **Original UI**: 10-line `index.html` rendering one hardcoded `a.subtract(b)` SVG on `#0f172a` with zero CSG operation controls, zero box dimension controls, no presets, and no SVG download.
- **Core Preservation Contract**: Must import and use `src/voxel_iso.js` (`VoxelGrid`, `exportIsometricSVG`) verbatim so `tests/test_voxel.mjs` remains 100% green.

## 2. Three Contrasting Design Directions
1. **Swiss Architectural Axonometric Drafting Sheet (Selected)**: Warm drafting vellum (`#f7f6f2`) with subtle 24px technical dot-grid, sharp 2px radii, hairline `#d6d3cb` rules, cobalt Volume A (`#0284c7`) vs vermilion Volume B (`#e11d48`), and crisp architectural spec readouts. Matches axonometric CAD and architectural model-making.
2. **Blueprint Cyanotype**: Deep Prussian blue paper with white wireframes. High charm, but conflicts with multi-color voxel shading from `VoxelGrid`.
3. **Dark Isometric Game Editor**: Pitch dark canvas with glowing neon edges. Overused AI-tool default.

## 3. Design System Tokens
- **Palette**: Drafting Vellum `#f7f6f2`, Sheet White `#ffffff`, Rule `#d6d3cb`, Technical Ink `#18181b`, Muted Slate `#52525b`, Cobalt A `#0284c7`, Vermilion B `#e11d48`, Teal Intersect `#0f766e`.
- **Typography**: Crisp grotesque sans (`'Helvetica Neue', 'Segoe UI', system-ui, sans-serif`) + `ui-monospace` (`tabular-nums`) for coordinates `(x, y, z)`, dimensions `(w, h, d)`, and voxel counts.
- **Layout**: `1440px` drafting sheet with dominant axonometric viewport + right-hand CAD parameter column; `390px` responsive stack with full-width SVG sheet on top.
