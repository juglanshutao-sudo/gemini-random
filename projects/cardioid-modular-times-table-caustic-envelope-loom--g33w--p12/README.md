# Cardioid & Modular Times-Table Caustic Envelope Loom

- **Batch / Slot**: `20261231-g33w` / `P12`
- **Category**: `B` (Interactive / AI / Systems)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Interactive HTML5 Canvas modular multiplication circle visualizer with continuous multiplier animation, caustic cusp invariants, and clean vector SVG export.

## Verified Results & Verification Notes

Python `unittest` verified chord count, cusp invariants (`m=2 -> 1`, `m=0 -> 0`), SVG export, and invalid input guards; `web/app.js` passed `node --check`.

## Interactive Browser Experience

Open `web/index.html` directly in a browser (zero external build steps).

## Reference Projects & Gap Analysis

- [Josephbakulikira/Times-Table-Cardioid](https://github.com/Josephbakulikira/Times-Table-Cardioid) — Processing/desktop sketch lacking standalone zero-build browser SVG export and Python caustic invariant API.
- [abdelkabirouadoukou/nth-roots-visualizer](https://github.com/abdelkabirouadoukou/nth-roots-visualizer) — Focuses on roots of unity without continuous fractional multiplier animation or downloadable vector SVG output.
- [CodeGolf Modular Multiplication Circle](https://codegolf.stackexchange.com/questions/168534/draw-a-times-table-also-called-modular-multiplication-circle-of-a-number-n) — Golfed rendering snippets without interactive controls, SVG export, or finite-input validation.

## V2 Adversarial Review Remediations

Reviewed by: R5 (Systems & Interactive QA).

- Fixed `parts.join('\\n')` literal-escape SVG corruption bug in `web/app.js` to `parts.join('\n')`, added outer `<circle>` element, and revoked blob object URL after download.
- Added `radius > 0` & `math.isfinite(multiplier)` validation and special-cased `m == 0` (`cusps = 0.0`) in `src/caustic.py`.

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
