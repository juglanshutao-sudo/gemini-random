# DESIGN.md — Kuramoto Phase Observatory

- **Aesthetic**: Nocturnal Firefly Phase Observatory — deep midnight twilight ground, soft phase-circle reticle ticks, bioluminescent lime-gold oscillator dots, and coral order-parameter vector with zero decorative box glows.
- **Surface Mode**: Experience / Live Telemetry Observatory.
- **Color Tokens (`:root`)**:
  - `--bg: #0B1020` (midnight twilight)
  - `--surface: #121A30` (observatory console) / `--surface-raised: #17213D`
  - `--border: #253352` / `--ring: #2E3F66` (reticle hairlines)
  - `--ink: #E8EEF8` / `--ink-muted: #9AA8C7` (contrast >= 5.9:1 on surface)
  - `--accent: #D4F259` (bioluminescent lime-gold oscillator phases, `--accent-ink: #0B1020`)
  - `--signal: #F97316` (order-parameter coral vector `r e^(iψ)`)
- **Typography**: `system-ui, -apple-system, "Segoe UI", Roboto, sans-serif` + `ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace` with `tabular-nums`.
- **Layout & Responsive**: Two-column observatory split (`1.15fr` reticle stage, `0.85fr` telemetry rail) capped at `1080px`; stacks cleanly below `900px`.
- **Signature Gesture**: Precision unit-circle reticle with 30° ticks, cardinal degree markers, dashed `r = 0.5` coherence threshold ring, and live order-parameter bar & vector.
- **Accessibility**: `:focus-visible` accent rings, labeled coupling slider, `aria-live="polite"` telemetry, `Space`/`R` shortcuts, `@media (prefers-reduced-motion: reduce)`.
- Hover token: `#C2E240` (`--accent-hover`).
