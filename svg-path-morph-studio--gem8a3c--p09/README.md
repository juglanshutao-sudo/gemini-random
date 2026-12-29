# SVG Parametric Blob, Waveform & Morph Studio (`P09`)

- **Batch**: `20261230-gem-8a3c`
- **Category**: `D`
- **Entrypoint**: `index.html`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Interactive SVG generator supporting closed Catmull-Rom organic blobs, harmonic waveforms, live Seed A↔B morph interpolation, bounded viewBox geometry, and downloadable self-contained SVG export.

## V2 → V3 Independent Review & Hardening
Reviewer B caught MAJOR scope mismatch (missing waveform & morph features) and viewBox clipping at irr=0.6/ten=1.0; V3 added full Waveform & Seed A↔B Morph modes, bounded radius <=145, and synced exported SVG styling.

## References
- [MDN Web Docs — SVG Paths (Cubic Bezier & Catmull-Rom Curves)](https://developer.mozilla.org/en-US/docs/Web/SVG/Tutorials/SVG_from_scratch/Paths)
- [Blobmaker / Haikei — Generative SVG Shape & Wave Tools](https://www.blobmaker.app/)
- [Catmull & Rom (1974) A Class of Local Interpolating Splines](https://en.wikipedia.org/wiki/Centripetal_Catmull%E2%80%93Rom_spline)
