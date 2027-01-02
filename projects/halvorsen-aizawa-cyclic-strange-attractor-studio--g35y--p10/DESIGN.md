# Design Direction — Halvorsen & Aizawa Observatory

- **Aesthetic**: Deep-Space 3D Attractor Observatory — precision scientific instrument aesthetic anchored in obsidian dark ground, velocity-mapped phase trajectories, and monospaced telemetry.
- **Palette (`:root`)**:
  - `--bg`: `#090C14` (observatory obsidian)
  - `--panel`: `#0F1623` (control deck)
  - `--surface`: `#141D2E` (input/button surface)
  - `--border`: `#1E2A3F` / `--border-strong`: `#2E3F5C`
  - `--text`: `#EEF2F7` (starlight cream)
  - `--muted`: `#94A3B8` (secondary label, WCAG AA >= 4.5:1)
  - `--amber`: `#F59E0B` (solar-amber high-velocity trajectory & primary CTA)
  - `--cyan`: `#38BDF8` (cyan low-velocity phase stream & focus ring)
  - `--ok`: `#34D399` / `--warn`: `#FB7185`
- **Typography**: System neo-grotesque UI (`system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`) paired with tabular monospace (`ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace`) for RK4 telemetry.
- **Layout & Responsive**: Two-column CSS Grid (`310px` control rail + responsive fluid viewport canvas with `aspect-ratio: 900 / 620`). Collapses to single-column with canvas on top below `900px`; zero horizontal overflow at `390px`.
- **Signature Interaction**: Interactive pointer drag orbit (yaw & pitch) + wheel zoom over a real-time velocity-colored RK4 phase portrait with optional twin-trajectory divergence overlay and 3D axis triad.
