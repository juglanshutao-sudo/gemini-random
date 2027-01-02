# Design System — Acoustics Doppler & Mach Cone Telemetry Sandbox

## Aesthetic Direction
**Aero-Acoustic Wind Tunnel Telemetry**: High-contrast dark radar glass (`#0B121E`), instrument slate cards (`#131D2E`), crisp cyan acoustic wavefronts (`#38BDF8`), and supersonic Mach shock amber (`#F59E0B`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#0B121E`
- `--surface`: `#131D2E`
- `--ink`: `#F1F5F9` (15.6:1 on `#131D2E`)
- `--muted`: `#9FB1C8` (7.9:1 on `#131D2E`)
- `--cyan`: `#38BDF8` (8.7:1 on `#131D2E`, dark text `#07131E` 9.7:1)
- `--amber`: `#F59E0B` (8.5:1 on `#131D2E`)

## Layout Architecture
Top acoustic regime ribbon showing live Mach classification (Subsonic / Transonic / Supersonic) above a wide wind-tunnel wavefront viewport and a compact instrument dock (Mach slider `0.0–2.4`, Emit Rate, Play/Pause/Step on-demand `rAF`, plus exact Mach half-angle $\mu = \arcsin(1/M)$ and forward/aft Doppler ratios).
