# Fermat Spiral & Golden-Angle Phyllotaxis Studio

- **Batch / Slot**: `20270101-g48a` / `P13`
- **Category**: `D` | **Exploration**: `False` | **Real-Demand**: `False`
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Interactive HiDPI HTML5 Canvas & Python generative geometry studio exploring Vogel's Fermat spiral phyllotaxis (r = c*sqrt(n), theta = n*alpha), contrasting the Golden Angle (137.507764 deg) parastichy packing against rational-angle spoke collapse.

## Key Verified V2 Highlights

- Interactive divergence-angle slider with one-click Golden Angle (137.5078 deg) and rational-spoke presets, plus nearest-neighbor CV uniformity verification in Python.
- R5 V2 hardening: eliminated per-frame canvas backing-store reallocation (sizing canvas only on DPR/resize changes) for smooth 60fps animation.

## Reference Projects & Gap Analysis

- **[p5.js Phyllotaxis Examples](https://p5js.org/)**: Requires p5.js runtime and lacks accompanying Python nearest-neighbor packing uniformity metrics and unit tests.
- **[Observable Phyllotaxis Notebooks](https://observablehq.com/)**: Cloud notebook format without offline self-contained HTML5 Canvas + Python analytical verification.
- **[Vogel (1979) Sunflower Head Model](https://doi.org/10.1016/0025-5564(79)90080-4)**: Foundational math biology paper without an interactive real-time divergence-angle comparison studio.

## Verification & Honest Constraints

- Automated unit tests (`python3 -m unittest discover -s tests -v`) pass in V2/V3.
- Independent adversarial review: R5 (Studios & Systems Engines QA). See `docs/review_log.md`.
- Sandbox constraints: `completed_local_pending_remote_push (no GitHub PAT in sandbox)`; `blocked_by_sandbox_chromium_zygote (JS syntax verified via node --check; Matplotlib PNGs visually verified via view_file)`.
