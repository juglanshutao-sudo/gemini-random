# Design System — 1-Bit Halftone & Dither Printmaking Studio

## Aesthetic Direction
**Classic Macintosh 1-Bit Printmaking Triptych**: Crisp letterpress newsprint ground (`#F3F1EC`), jet black printer ink (`#141414`), steel slate borders (`#2A2A2A`), and vermilion registration mark accent (`#C23B22`). Uses exact `src/dither_core.js` algorithms (`bayerDither`, `floydSteinbergDither`, `atkinsonDither`) side-by-side in a 3-plate comparison gallery.

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#F3F1EC`
- `--surface`: `#FFFFFF`
- `--ink`: `#141414` (18.5:1 on `#FFFFFF`)
- `--muted`: `#4D4A44` (8.3:1 on `#FFFFFF`)
- `--accent`: `#B53019` (6.3:1 on `#FFFFFF`, white text 6.3:1)

## Layout Architecture
Top press control bar (Procedural Test Plate selector, Contrast & Exposure sliders, 1-Bit Ink/Paper Palette selector) above a responsive 3-column printmaking triptych comparing Bayer 4×4 Ordered, Serpentine Floyd-Steinberg, and Bill Atkinson Error Diffusion side by side with live black-pixel density readouts.
