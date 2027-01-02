# DESIGN.md — Pan-Xu-Zhou (2010) 3D Chaos Attractor Lab

## 1. Visual Diagnosis of Prior Version
- Generic `#0b1020` / `#0f172a` dark-blue template shared across hundreds of unrelated pages.
- Fixed `660x460` canvas floating in a large empty void with zero coordinate graticule, no projection switching, no velocity/depth encoding, and no responsive layout at `390px`.
- Unstyled default browser range slider and single flat cyan polyline.

## 2. Three Substantially Distinct Upgrade Directions Considered
1. **Tektronix Oscilloscope / Scientific Instrument Workbench (Selected)**: Deep matte carbon-slate (`#0c1013`) instrument chassis, recessed phosphor viewport (`#06090c`) with calibrated hairline graticule ticks, velocity-mapped phosphor-emerald (`#2ee6a6`) to amber (`#f5a623`) phase trajectory, tabular-nums telemetry rail, and 3D drag-to-orbit + orthogonal plane switching (`3D`, `X-Z`, `X-Y`, `Y-Z`).
   - *Why chosen*: Matches the physical vernacular of nonlinear dynamics & analog chaos circuits while maximizing trajectory legibility and direct manipulation.
2. **Daylight Scientific Monograph Plate**: Crisp white paper with fine black ink phase portraits and side marginalia.
   - *Why rejected*: High-density 9,000-step overlapping chaos orbits lose depth separation on white without phosphor luminance accumulation.
3. **Full-Bleed Kinetic Gallery Poster**: Edge-to-edge animated attractor with floating minimalist HUD pills.
   - *Why rejected*: Hides quantitative telemetry (`∇·F`, equilibria `E±`, parameter `c`) that physics learners need continuously visible.

## 3. Design Tokens & Craft Rules
- **Palette**: `--chassis: #0c1013`, `--scope-bg: #06090c`, `--rule: rgba(214,228,236,0.12)`, `--ink: #e8eff3`, `--ink-muted: #8a9ba8`, `--phosphor: #2ee6a6`, `--amber: #f5a623`.
- **Typography**: Clean geometric sans (`"Inter", "PingFang SC", "Noto Sans SC", system-ui, sans-serif`) for UI labels; monospace with `font-variant-numeric: tabular-nums` exclusively for equations, coordinates, and live readouts.
- **Layout**: Asymmetric 2-column workbench on desktop (`1fr` full-height viewport + `340px` instrument rail, hairline dividers, zero nested cards); stacked single-column flow at `<= 900px` (`390px` mobile verified).
- **Preserved Contracts**: Exact Pan-Xu-Zhou (2010) RK4 ODE (`a=10, b=8/3`, `c ∈ [18, 28]`), `#sc` range input, `#vc` readout, `#cv` canvas, 100% offline single-file HTML.
