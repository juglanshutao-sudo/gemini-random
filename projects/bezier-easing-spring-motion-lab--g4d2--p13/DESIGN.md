# Design System — Cubic Bézier & RK4 Spring Motion Lab

## Aesthetic Direction
**Swiss Kinetic Typography Studio**: Stark gallery white (`#FFFFFF`), precision hairline rules (`#D4D8E1`), signal vermilion cubic-Bézier curve (`#C81E1E`), and royal indigo RK4 spring response (`#3730A3`). Directly executes `src/motion_curves.js` (`cubicBezier`, `simulateSpring`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#F8F9FB`
- `--surface`: `#FFFFFF`
- `--ink`: `#111827` (17.4:1 on `#FFFFFF`)
- `--muted`: `#4B5563` (7.5:1 on `#FFFFFF`)
- `--vermilion`: `#C81E1E` (5.7:1 on `#FFFFFF`, white text 5.7:1)
- `--indigo`: `#3730A3` (9.4:1 on `#FFFFFF`)

## Layout Architecture
Side-by-side Swiss curve viewport (overlaying both Bézier easing and RK4 spring step response with draggable `P1`/`P2` handles) and parameter inspector (stiffness, damping, mass, CSS `cubic-bezier(...)` readout, damping ratio $\zeta$, overshoot %, and on-demand Replay Track animation).
