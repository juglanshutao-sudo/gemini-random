# DESIGN.md — Convex Hull Studio

- **Aesthetic**: Swiss Cartographic Drafting Table — quiet architectural vellum sheet with hairline millimeter grids, 2px rectangular controls, and zero decorative gradients or glows.
- **Surface Mode**: Operate / Technical Studio.
- **Color Tokens (`:root`)**:
  - `--bg: #FAF9F5` (drafting vellum)
  - `--surface: #F2EFE6` (control tray)
  - `--plate: #FFFFFF` (frame & input background)
  - `--border: #C9C4B5` / `--border-strong: #9A9382` (architectural rules)
  - `--ink: #1E293B` (technical slate) / `--ink-muted: #475569` (labels, >= 6.9:1 on vellum)
  - `--accent: #1D4ED8` (blueprint blue hull perimeter) / `--accent-tint: rgba(29, 78, 216, 0.09)`
  - `--signal: #DC2626` (signal crimson pivot & Rotating Calipers diameter)
- **Typography**: `"Helvetica Neue", Helvetica, Arial, system-ui, sans-serif` for UI, `ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace` with `tabular-nums` for coordinates and metrics (100% offline system stack).
- **Layout & Responsive**: Two-column CSS grid (`304px minmax(0, 1fr)`) capped at `1280px`; collapses cleanly to a single stacked column at `@media (max-width: 900px)` with `2x2` metric readout grid and scaled canvas coordinate mapping (`cv.width / rect.width`).
- **Signature Gesture**: Major/minor drafting grid with top/left pixel scale ticks, live crosshair coordinate readout, and high-contrast blueprint-vs-crimson hull/calipers overlay.
- **Accessibility**: `:focus-visible` outlines, explicit `<label for>`, `aria-live="polite"` metrics, keyboard shortcuts (`G` generate, `C` clear), `@media (prefers-reduced-motion: reduce)`.
- Secondary tokens: `#1E40AF` (`--accent-hover`), `#DBD6C7` (`--border`), `#EDEAE0` (`--grid-minor`).
