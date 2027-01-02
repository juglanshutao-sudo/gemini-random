# Phyllotaxis Vogel Golden-Angle Spiral Loom & Parastichy Analyzer

- **Batch / Slot**: `20261231-g30t` / `P12`
- **Category**: `B` (Interactive / AI / Systems)
- **Stage**: `V3` (Verified)
- **Entry Point**: `web/index.html`

## Overview

Generative botanical phyllotaxis studio and Python geometry engine simulating Vogel's spiral (`r = c√n, θ = n·α`), automatically detecting Fibonacci parastichy pairs (e.g. 21/34, 34/55, 55/89) and exporting crisp floating-point SVG patterns.

## Core Mechanism

Vogel golden-angle spiral generator, adaptive nearest-neighbor parastichy detector covering up to `max(120, int(0.35*n))` index offsets, non-negative HSL hue wrapping, and float-precision SVG export.

## Reference Projects & Gap Analysis

- https://github.com/cameronrye/uzumaki
- https://github.com/HHogg/sysplot
- https://gist.github.com/4316196

**Gap Analysis**: Existing phyllotaxis demos draw static spirals without automated parastichy-pair extraction at large floret counts (`n=1000`) or clean SVG export. This loom detects Fibonacci parastichies dynamically and exports vector artwork.

## Key Verified Results

- Accurately detects Fibonacci parastichy pairs across `n=150..1000` (including `(34, 55)` and `(55, 89)` at golden angle `137.507764°`).
- **4/4 Python unit tests passing** + `node --check web/app.js` PASS.

## V0–V3 Iteration Summary

- **V0**: Registered slot `P12` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (1 independent systems & interactive QA reviewer (R5)) followed by targeted fixes: Expanded parastichy neighbor window from fixed `±60` to adaptive `max(120, int(0.35*n))` (now accurately detecting `(55, 89)` at `n=1000`), wrapped negative HSL hues via `((h % 360) + 360) % 360`, and preserved floating-point SVG `viewBox`/dimensions.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
