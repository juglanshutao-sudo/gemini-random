# DESIGN.md — Tentai Show (Spiral Galaxies) CSP Solver Studio

- **Aesthetic Direction**: Celestial Star-Chart Puzzle Atlas — deep astronomical indigo ground, crisp gold symmetry pivots, and nebula-teal constellation borders dynamically drawn between distinct galaxies.
- **Exact `:root` Palette Tokens**:
  - `--bg: #0D1321` | `--surface: #141D32` | `--surface-deep: #090E19`
  - `--border: #273552` | `--border-subtle: #1D2942`
  - `--text: #F8FAFC` | `--muted: #A6B5CB`
  - `--gold: #FBBF24` | `--gold-ring: #0D1321`
  - `--teal: #2DD4BF` | `--teal-ink: #042F2E`
  - `--ok-bg: #064E3B` | `--ok-text: #A7F3D0` | `--err-bg: #7F1D1D` | `--err-text: #FECACA`
- **Typography**: System serif (`Georgia, "Palatino Linotype"`) for atlas title; `system-ui` for controls; `ui-monospace` for coordinates, chart labels, and observatory logs.
- **Layout & Responsive Structure**: Two-column layout (`1.45fr` square star-chart board + `310px` control sidebar) collapsing cleanly below `900px` with `aspect-ratio: 1` board and zero overflow at `390px`.
- **Accessibility & Motion**: Cells converted to native `<button>` elements with `role="gridcell"` and descriptive `aria-label`s, `:focus-visible` gold outline ring, `aria-live="polite"` status and log regions, and `@media (prefers-reduced-motion: reduce)`.
- **Domain Signature Gesture**: Automatic nebula-teal (`#2DD4BF`) perimeter tracing between adjacent cells belonging to different galaxies, framing each 180°-symmetric region like a plotted star-chart constellation.
