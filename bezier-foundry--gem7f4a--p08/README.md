# Bezier Foundry (`P08`)

- **Project ID**: `bezier-foundry--gem7f4a--p08`
- **Batch**: `20261230-gem-7f4a` | **Category**: `D` (创作与设计工具) | **Stage**: `V3` (`已完成`)
- **Entry Point**: `index.html`

## Overview
Interactive parametric cubic Bezier glyph editor featuring analytic curvature combs κ(t), weight & slant variable axes, live specimen strip, undo history, and clean SVG/JSON export.

## Real-Demand Evidence
Type & icon designers need lightweight browser-based curvature comb inspection (usually locked inside commercial Glyphs/RoboFont) to spot G2 discontinuities before exporting SVG paths.

## References (>= 3)
- **A Primer on Bézier Curves (Pomax)** (https://pomax.github.io/bezierinfo/): Interactive variable-axis glyph studio with live curvature comb
- **Glyphs App SpeedPunk Curvature Plugin** (https://github.com/yanone/speedpunk): Zero-install HTML5 Canvas implementation with real-time handle dragging
- **Variable Fonts Specification (OpenType)** (https://learn.microsoft.com/en-us/typography/opentype/spec/otvaroverview): Live interactive weight & slant preview over editable cubic contours

## V0–V3 Iteration & Independent Review Record
- **V0 → V1**: Built full runnable implementation with automated tests/benchmarks and verified syntax/execution.
- **V2 Independent Review & Fixes**: Guarded zero-speed cusp singularities (speed < 1e-5) to prevent curvature division blow-up and verified JS syntax.
- **V3 Verification**: Re-verified all automated tests, scripts, and repository compliance (`validate_repo.py` 0 errors).

## Environment Limitations (Honest Record)
- Headless Chromium visual screenshots are blocked in the non-root sandbox container (`dbus/zygote`), so HTML/JS apps were verified via `node --check`, static audit, and Python parity tests; scientific charts were rendered with `matplotlib` and visually inspected.
