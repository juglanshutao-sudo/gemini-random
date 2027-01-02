# Design System — Apollonian Gasket Descartes Circle Loom

## Aesthetic Direction
**Renaissance Compass & Parchment Folio**: Museum drafting vellum (`#F8F4EC`), deep Prussian blue tangent arcs (`#1B3B6F`), antique bronze curvature numerals (`#8A5A12`), and crisp hairline borders (`#D6CBB8`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#F8F4EC`
- `--surface`: `#FFFDF9`
- `--ink`: `#1B2432` (15.1:1 on `#FFFDF9`)
- `--muted`: `#4E5B6E` (6.8:1 on `#FFFDF9`)
- `--prussian`: `#1B3B6F` (11.1:1 on `#FFFDF9`, white text 11.1:1)
- `--bronze`: `#8A5A12` (5.7:1 on `#FFFDF9`)

## Layout Architecture
Top toolbar (Descartes quadruple presets `(-1,2,2,3)`, `(-6,11,14,15)`, `(-3,6,7,10)`, max curvature / depth slider, curvature labels toggle) above a centered circular drafting plate and bottom telemetry strip showing total tangent circles, max bend $k$, and Descartes theorem verification.
