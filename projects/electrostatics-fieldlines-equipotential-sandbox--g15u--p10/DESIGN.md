# DESIGN.md — Electrostatics Field Lines & Equipotential Lab

- **Aesthetic Direction**: Physics Textbook Copperplate & Polarity Lab — clean archival white plate with deep navy field lines, crimson positive sources, cobalt negative sinks, subtle dotted equipotentials, and a dashed Gauss loop.
- **Root Palette Tokens**: `--archival-bg: #f9fafb`, `--paper: #ffffff`, `--navy: #0f172a`, `--pos-crimson: #dc2626`, `--neg-cobalt: #2563eb`, `--gauss-teal: #0f766e`, `--slate: #334155`, `--rule: #cbd5e1`.
- **Typography Stack**: Display serif (`Georgia, Cambria, "Times New Roman", serif`), UI sans (`system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`), tabular monospace (`ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace`) for Gauss flux telemetry.
- **Layout & Responsive**: Full-width plate header and wrapping toolbar above a framed interactive canvas figure; `overflow-x: clip` and responsive rules stack cleanly below `900px` down to `390px`.
- **Accessibility**: Explicit `<label for="...">` bindings, `aria-label` on controls and canvas, `aria-live="polite"` flux readout, cobalt `:focus-visible` outlines, and `prefers-reduced-motion` support.
- **Domain Signature Gesture**: Archival coordinate grid, copperplate field lines with directional polarity chevrons, crisp dashed Gauss flux perimeter, and unified pointer-capture dragging for mouse and touch.
- **Offline Integrity**: Cleanly separated `index.html`, `style.css`, and `app.js` with zero external CDNs or network assets.
