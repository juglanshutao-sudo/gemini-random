# Design — FitzHugh-Nagumo Excitable Neuron Phase Sandbox

- **Aesthetic Direction**: Electrophysiology Patch-Clamp Oscilloscope (calm low-glare lab instrument bay with crisp calibrated graticules).
- **Palette Tokens (`:root`)**:
  - `--scope-bg: #0B111A`, `--panel-bg: #111926`, `--panel-raised: #162132`
  - `--grid-line: #1E2D42`, `--border-subtle: #25364F`
  - `--ink-primary: #E6EDF7`, `--ink-muted: #93A4BC`
  - `--ap-cyan: #38BDF8` (action potential `v(t)` & primary trajectory)
  - `--rec-coral: #FB7185` (recovery `w(t)` & cubic `v`-nullcline)
  - `--null-lime: #A3E635` (linear `w`-nullcline & stable equilibria)
  - `--trace-amber: #FBBF24` (secondary trajectory trace)
- **Typography**: Clean instrument sans (`system-ui`, `Segoe UI`, `Roboto`) paired with tabular oscilloscope monospace (`ui-monospace`, `SFMono-Regular`, `Menlo`, `Consolas`).
- **Layout & Responsive**: Compact rig header, `300px` left control rack, and dual-screen XY + Time Base oscilloscope bay; stacks vertically under `900px` with `aspect-ratio: 520 / 420` canvases and scaled pointer seeding.
- **Signature Gesture**: Synchronized dual oscilloscope (`v–w` phase plane + `v(t)/w(t)` time base) with calibrated graticules, live equilibrium stability classification, pulse-window shading, and click-to-seed RK4 trajectories.
