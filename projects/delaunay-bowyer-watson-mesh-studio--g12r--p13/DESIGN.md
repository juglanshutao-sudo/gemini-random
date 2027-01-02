# DESIGN.md — Bowyer-Watson Delaunay Mesh Studio

- **Aesthetic**: Architectural Topographic Wireframe Blueprint (deep Prussian drafting sheet with chalk-white geometry and monospaced CAD annotations).
- **Palette (`:root`)**:
  - `--bg: #0D1B2A` / `--sheet: #102437` / `--surface: #132A40`
  - `--ink: #EDF2F7` / `--ink-muted: #9FB3C8`
  - `--mesh: #EDF2F7` (Delaunay wireframe edges)
  - `--circum: #F4A261` (circumcircle amber inspection ring)
  - `--voronoi: #2EC4B6` (Voronoi dual dashed segments & PASS indicator)
- **Typography**: System sans for headings and controls; `ui-monospace` with `tabular-nums` for CAD status strip, cursor coordinates, vertex IDs, and verification summary.
- **Layout & Responsive**: Asymmetric drafting layout (`minmax(0, 1fr) 268px`) with toolbar, SVG sheet, and 4-cell CAD footer strip; stacks cleanly below `900px` and wraps the CAD strip into 2x2 cells below `520px`.
- **Domain Signature Gesture**: Hover-triggered **circumcircle inspection** rendered in amber over the Prussian grid alongside toggleable teal Voronoi dual segments and live empty-circumcircle invariant verification from `src/delaunay.js`.
- **Accessibility & Offline**: Split into `index.html`, `style.css`, and ES module `app.js` with zero external CDN requests; `:focus-visible` amber ring, `aria-live` invariant badge, and reduced-motion support.
