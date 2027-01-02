# Design System — Mandelbrot, Julia & Cantor Dust Plate Gallery

## Aesthetic Direction
**Indigo Mathematical Plate Gallery**: Midnight indigo ground (`#0C1021`), slate-blue gallery frames (`#151D36`), cerulean escape highlights (`#60A5FA`), and crisp snow typography (`#F1F5F9`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#0C1021`
- `--surface`: `#151D36`
- `--ink`: `#F1F5F9` (15.5:1 on `#151D36`)
- `--muted`: `#A8B7D4` (8.3:1 on `#151D36`)
- `--cerulean`: `#60A5FA` (7.0:1 on `#151D36`, dark text `#0A1124` 7.9:1)

## Layout Architecture
Asymmetric gallery layout: wide escape-time viewport on the left, compact parameter rail on the right (Mode: Mandelbrot / Julia Set / 2D Cantor Dust, Julia complex seed $c_r, c_i$ sliders, Max Iterations, click on Mandelbrot to transfer $c$ directly to Julia mode).
