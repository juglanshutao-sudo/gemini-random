# Design System — Pelagic Boids & Predator Ecosystem Scope

## Aesthetic Direction
**Deep Reef Pelagic Ecology Scope**: Abyssal ocean teal (`#071A24`), deep marine slate cards (`#0E2836`), bioluminescent cyan prey (`#22D3EE`), and coral-rose apex predators (`#FB7185`). Directly executes `src/boids_engine.js` (`BoidsEngine.Ecosystem`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#071A24`
- `--surface`: `#0E2836`
- `--ink`: `#ECFDF5` (15.0:1 on `#0E2836`)
- `--muted`: `#9BC0CE` (7.8:1 on `#0E2836`)
- `--cyan`: `#22D3EE` (9.2:1 on `#0E2836`, dark text `#05161F` 10.6:1)
- `--coral`: `#FB7185` (6.8:1 on `#0E2836`)

## Layout Architecture
Full-bleed marine viewport paired with a side telemetry deck (Prey & Predator population sliders, Play/Pause/Step on-demand `rAF`, Reseed, and live mean predator energy & flock polarization telemetry).
