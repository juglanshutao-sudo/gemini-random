# DESIGN.md — Hitomezashi Sashiko Binary Stitch Loom

- **Aesthetic Direction**: Boro Indigo & Raw Cotton Sashiko Textile Studio — tactile aizome dyed linen ground with subtle CSS weave grain, unbleached cotton running stitches, and madder-red selvedge parity markers.
- **Exact `:root` Color Tokens**:
  - `--bg-aizome: #16263E` | `--bg-cloth-deep: #0F1B2E` | `--bg-cloth-mid: #233B61`
  - `--surface-loom: #1C2F4C` | `--surface-input: #101D30`
  - `--border-thread: #334F76` | `--border-cotton: rgba(245, 241, 230, 0.24)`
  - `--thread-cotton: #F5F1E6` | `--text-muted: #CBD5E1`
  - `--accent-madder: #BE123C` | `--accent-madder-hover: #9F1239`
- **Typography Tokens**:
  - `--font-serif: "Iowan Old Style", "Palatino Linotype", Georgia, serif`
  - `--font-sans: system-ui, -apple-system, "Segoe UI", sans-serif`
  - `--font-mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace`
- **Layout & Responsive Structure**:
  - Dashed-stitch cloth header with live grid/stitch/split metrics -> asymmetric 2-column studio (1.25fr loom canvas, 0.75fr control drawer with binary inputs, bit-strip toggles, presets, and SVG export).
  - Stacks cleanly at `@media (max-width: 900px)` with square `aspect-ratio: 1 / 1` canvas and `overflow-x: clip`.
- **Domain Signature Gesture**: Direct clickable madder-red selvedge ticks on the loom margins (with scaled pointer coordinates) and tactile `0`/`1` bit-strip button arrays synchronized live with bipartite 2-coloring.
- **Accessibility & Motion**: Full `<label for>` and `aria-pressed` bindings on every bit toggle, high-contrast cotton-on-indigo palette, SVG Blob URL revocation, and `prefers-reduced-motion` support.
