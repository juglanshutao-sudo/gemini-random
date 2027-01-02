# DESIGN.md — Halftone & Weighted Stippling Studio (`--g51a--p13`)

## 1. Baseline Audit & Defects
- **Original UI**: Static 600×450 sine-wave dot grid with zero controls, zero algorithm switching, and none of the dithering/stippling modes implemented in `src/halftone_engine.py`.
- **Core Preservation Contract**: Keep `src/halftone_engine.py` and `tests/test_halftone.py` untouched; expose AM Halftone, Ordered Bayer 4×4, Floyd-Steinberg Error Diffusion, and Weighted Lloyd Stippling interactively in `web/app.js`.

## 2. Three Contrasting Design Directions
1. **Letterpress Printmaker's Proofing Press (Selected)**: Archival warm cotton paper (`#f4efe4`), rich litho carbon ink (`#18181b`), registration-mark vermilion (`#b91c1c`), and hairline press borders. Authentic to halftone screening and stipple engraving.
2. **Dark Photo Lab**: Black background with inverted white dots. Loses print-proof legibility.
3. **Generic Graphic Editor**: Gray toolbars with icon clutter. Over-engineered for a focused algorithm studio.

## 3. Design System Tokens
- **Palette**: Archival Paper `#f4efe4`, Press Sheet `#fbf9f3`, Border `#d4cbb8`, Litho Ink `#18181b`, Muted `#57534e`, Registration Red `#b91c1c`.
- **Typography**: Editorial serif (`Georgia, serif`) title + clean sans controls + `ui-monospace` (`tabular-nums`) for dot/point metrics.
- **Layout**: `1440px` dominant proof plate + press parameter rail; `390px` stacked proof sheet above compact algorithm tabs.
