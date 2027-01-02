# DESIGN.md — Cubic Bézier de Casteljau & Curvature Comb Studio

## 1. Aesthetic Direction & Anti-Template Rationale
- **Theme**: *Bauhaus CAD Drafting Board* — warm parchment-ivory (`#F7F4EC`) engineering vellum with fine drafting-grid lines, deep Prussian blue (`#133C55`) cubic Bézier spline, vermilion (`#D6452A`) curvature comb & envelope, and burnished amber (`#C97A16`) de Casteljau recursive tangent construction.
- **Macro Layout**: Top full-width drafting board above a balanced 3-column horizontal instrument deck (Parameter & Comb Sliders | Layer Toggles & Presets | Differential Geometry Telemetry), completely distinct from left/right sidebar studios and fitting strictly inside `1440×900`.
- **Typography**: Geometric sans headings paired with crisp tabular monospace (`ui-monospace`) for $B(t)$, speed $|B'(t)|$, signed curvature $\kappa(t)$, arc length, and inflection points.

## 2. Substantive Upgrade Directions
1. **High-Contrast Vellum CAD Canvas**: Upgraded drafting canvas to `920×440` with subtle coordinate grid, curved-comb outer envelope polyline connecting comb tips, clear P0–P3 draggable handles (mouse + touch), and non-overlapping coordinate callouts.
2. **Horizontal 3-Column Instrument Deck**: Replaced cramped side-column text dumps with a balanced bottom instrument strip containing sliders, clean toggles, curve shape presets (*S-Inflection*, *Loop Cusp*, *Arch*), and structured 2×3 telemetry cells.
3. **Zero-Overflow Desktop & Mobile Ergonomics**: Locked desktop framing cleanly into `1440×900` with zero scroll, and stacked cleanly to single column at `390×844` with zero horizontal overflow and balanced title wrapping.

## 3. Tokens & Constraints
- Ground: `#F7F4EC` | Drafting Paper: `#FCFBF7` | Grid: `#E6E0D3` | Border: `#CFC7B8`
- Primary Ink: `#14191F` | Prussian Blue: `#133C55` | Vermilion: `#D6452A` | Amber: `#C97A16`
- Breakpoints: Desktop `>= 880px` (top board + 3-col deck); Mobile `< 880px` (single column stack).
