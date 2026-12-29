# Lissajous & Damped Harmonograph Oscilloscope Studio (`lissajous-phase-oscilloscope--gem3f9e--p02`)

- **Batch**: `20261230-gem-3f9e` · **Slot**: `P02` · **Category**: `A`
- **Entrypoint**: `index.html` · **Independent Reviews**: `1`

## Overview
CRT phosphor oscilloscope simulator rendering 2-axis Lissajous figures and damped multi-frequency harmonograph curves with interactive phase sweep, frequency ratios, damping, and PNG export.

## Independent Audit & V3 Iteration
Reviewer A flagged MAJOR idle 60fps shadowBlur redraw when Phase Sweep is off and phR slider max 6.28 < 2pi; V3 wired input/change listeners, guarded loop() behind sweep, and updated phR max to 6.2832.

## References
- [Ashton, A. (2003) Harmonograph: A Visual Guide to the Mathematics of Music](https://www.woodenbooks.com/)
- [Wolfram MathWorld: Lissajous Curve](https://mathworld.wolfram.com/LissajousCurve.html)
- [MDN CanvasRenderingContext2D API Reference](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D)
