# DESIGN.md — Dragon Curve Paper-Folding L-System Loom

- **Aesthetic Direction**: Origami Washi & Lacquer Studio — serene warm rice-paper gallery mat framing crisp lacquer-crimson and indigo paper-fold fractals with charcoal crease annotations.
- **Root Palette Tokens**: `--washi-bg: #f7f3eb`, `--washi-mat: #efe9dd`, `--washi-card: #fffdf9`, `--lacquer-crimson: #b91c1c`, `--indigo: #1d4ed8`, `--charcoal: #1f2937`, `--stone-muted: #57534e`, `--rule: #d6cec0`.
- **Typography Stack**: Display serif (`Georgia, "Palatino Linotype", "Times New Roman", serif`), UI sans (`system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`), tabular monospace (`ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace`).
- **Layout & Responsive**: Two-column gallery layout (`310px minmax(0, 1fr)`) collapsing cleanly to a single column below `900px` with reduced mat padding for `390px` viewports and `overflow-x: clip`.
- **Accessibility**: Explicit `<label for="...">`, `aria-label` on controls and canvas, `aria-live="polite"` metrics region, indigo `:focus-visible` outlines, and `prefers-reduced-motion` transition disabling.
- **Domain Signature Gesture**: Gallery mat framing with subtle registration corner marks on the washi canvas, crimson-to-indigo fold-step progression (dual-color antipodal strands on Twin-Dragon), and live mountain/valley crease count legend.
- **Offline Integrity**: Zero external CDNs, fonts, or network assets; SVG export matches the washi & lacquer palette.
