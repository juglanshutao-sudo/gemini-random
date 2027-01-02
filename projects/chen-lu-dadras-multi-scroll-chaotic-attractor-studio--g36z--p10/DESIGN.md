# Design System — Chen / Lü / Dadras Chaotic Attractor Oscilloscope

## Aesthetic Direction
**Oscilloscope Phosphor Phase-Space Analyzer**: Deep CRT emerald-black (`#08100E`), instrument bezel (`#101E1B`), glowing phosphor mint trajectory (`#34D399`), and crisp graticule ticks (`#1E3D35`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#08100E`
- `--surface`: `#101E1B`
- `--ink`: `#ECFDF5` (16.4:1 on `#101E1B`)
- `--muted`: `#9BC3B6` (8.7:1 on `#101E1B`)
- `--mint`: `#34D399` (9.3:1 on `#101E1B`, dark text `#051A13` 10.4:1)

## Layout Architecture
Oscilloscope CRT viewport on the left showing 3D RK4-integrated strange attractors projected with interactive azimuth rotation, paired with a compact signal-generator dock on the right (Chen / Lü / Dadras selector, Projection Plane XY/XZ/YZ, Azimuth slider, Steps slider).
