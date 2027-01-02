# DESIGN.md — Swiss Cartographic Continuous-Curve Monograph

- **Aesthetic direction**: Swiss typographic cartography plate on crisp alpine paper (`#FAF9F5`) with jet ink rules (`#111315`), Prussian blue curve progression (`#3B82F6` → `#1E40AF` → `#172554`), and vermilion locality-jump highlights (`#DC2626`). Zero external CDNs.
- **Root Palette & Typography Tokens (`:root`)**:
  - `--bg-alpine: #faf9f5`, `--bg-plate: #ffffff`, `--bg-tint: #f2f0e8`
  - `--ink-swiss: #111315`, `--ink-secondary: #434952`, `--ink-muted: #616975`
  - `--rule-hairline: #d4d1c7`, `--rule-strong: #111315`
  - `--curve-blue: #1e40af`, `--curve-blue-light: #3b82f6`, `--curve-blue-deep: #172554`, `--accent-vermilion: #dc2626`
  - `--font-sans: "Helvetica Neue", "Inter", "IBM Plex Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`
  - `--font-mono: "IBM Plex Mono", "JetBrains Mono", "SFMono-Regular", ui-monospace, Menlo, monospace`
- **Layout & Responsive Structure**: Root HTML split cleanly into `style.css` and ES module `app.js` importing `./src/curves.js`. Asymmetric 2-column monograph grid (`minmax(0, 1.25fr) minmax(290px, 0.75fr)`) collapsing to 1 column at `@media (max-width: 900px)` with responsive `aspect-ratio: 1 / 1` SVG plate.
- **Domain Signature Gesture**: Prussian-blue progressive path coloring paired with dashed vermilion highlights on non-local steps (`L1 > 1`), exact order/segment/discontinuity telemetry table, cancellable trace animation, and Blob-revoked SVG export.
