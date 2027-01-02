# Design System — Cardioid & Modular Caustic Envelope Loom

## Aesthetic Direction
**Dark Brass & Gold Optical Caustic Instrument**: Deep obsidian velvet optical bench (`#0D1017`), burnished gold caustic chords (`#E8B954`), warm ivory text (`#F4EFE6`), and copper telemetry accents (`#D98A4E`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#0D1017`
- `--surface`: `#161B26`
- `--ink`: `#F4EFE6` (16.4:1 on `#161B26`)
- `--muted`: `#B4BCCB` (8.7:1 on `#161B26`)
- `--gold`: `#E8B954` (10.1:1 on `#161B26`, dark text `#14120D` 10.6:1)

## Layout Architecture
Full-height optical viewport on the left (square high-DPI canvas showing chord envelope $i \mapsto (k \cdot i) mod N$) paired with a brass-ruled instrument dock on the right (Presets: Cardioid $k=2$, Nephroid $k=3$, Epicycloid $k=4$, Star $k=51$; live $N$ & $k$ sliders; on-demand `requestAnimationFrame` Sweep Play/Pause).
