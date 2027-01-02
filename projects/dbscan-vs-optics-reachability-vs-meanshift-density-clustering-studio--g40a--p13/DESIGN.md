# DESIGN.md — Density Clustering Studio

- **Aesthetic**: Nordic Data Cartography Studio (cool alabaster map sheet, crisp hairline slate rules, zero shadows or glows).
- **Palette (`:root`)**:
  - `--bg: #F4F6F9` (cool alabaster ground)
  - `--surface: #FFFFFF` / `--surface-subtle: #EDF1F6`
  - `--ink: #141C2B` / `--ink-muted: #475569`
  - `--accent: #0F4C81` (fjord blue active state)
  - Categorical Okabe-Ito-inspired cluster ramp: `#0072B2`, `#D55E00`, `#009E73`, `#8E4B8A`, `#B4690E`, `#0E7490`, noise `#64748B`.
- **Typography**: System sans (`-apple-system, BlinkMacSystemFont, "Segoe UI", "Inter", system-ui, sans-serif`) for UI and `ui-monospace` with `tabular-nums` for radius readouts, axis ticks, and live cluster counts.
- **Layout & Responsive**: Two-column workspace (`minmax(0, 1fr) 296px`) pairing the spatial projection and reachability chart with a right parameter rail; collapses cleanly to a single column at `<= 900px` with `overflow-x: clip`.
- **Domain Signature Gesture**: Synchronized **OPTICS Reachability Profile** bar plot directly below the scatter canvas, rendering live computed reachability distances with a dashed `eps * 0.70` extraction cutoff rule.
- **Accessibility & Offline**: 100% offline with zero external CDN dependencies; visible `:focus-visible` outlines, explicit `<label for>`, `aria-label`, and `@media (prefers-reduced-motion: reduce)`.
