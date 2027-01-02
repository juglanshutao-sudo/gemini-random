# Design System — Catmull-Rom Centripetal & Arc-Length Spline Bench

## Aesthetic Direction
**Editorial Parameterization Bench**: Studio paper white (`#FAFAFA`), deep teal centripetal spline $\alpha=0.5$ (`#0F766E`), crimson uniform spline $\alpha=0$ (`#BE123C`), and amber chordal spline $\alpha=1$ (`#92400E`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#F4F5F6`
- `--surface`: `#FFFFFF`
- `--ink`: `#111827` (17.4:1 on `#FFFFFF`)
- `--muted`: `#4B5563` (7.5:1 on `#FFFFFF`)
- `--teal`: `#0F766E` (5.4:1 on `#FFFFFF`, white text 5.4:1)
- `--crimson`: `#BE123C` (6.1:1 on `#FFFFFF`)

## Layout Architecture
Top alpha-comparison toolbar (Centripetal $\alpha=0.5$, Uniform $\alpha=0$, Chordal $\alpha=1$, Overlay All toggle, Arc-Length Ticks toggle, Tight-Cusp Test Preset) above a full-width interactive draggable spline canvas with live arc-length readout.
