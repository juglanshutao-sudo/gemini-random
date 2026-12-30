# Half-Plane Intersection & Simple Polygon Convex Kernel Inspector

- **Batch / Slot**: `20261231-g30t` / `P13`
- **Category**: `E` (Interactive / AI / Systems)
- **Stage**: `V3` (Verified)
- **Entry Point**: `web/index.html`

## Overview

Interactive computational geometry workbench and O(n log n) deque-based half-plane intersection engine computing exact convex kernels of simple polygons (star-shapedness testing) with real-time vertex dragging and feasibility diagnostics.

## Core Mechanism

Angular-sorted double-ended queue half-plane intersection with ±π wrap-around deduplication, dynamic coordinate-scaled bounding box, exact star-shaped kernel area/centroid calculation, and DPR/CSS-scaled canvas pointer mapping.

## Reference Projects & Gap Analysis

- https://github.com/gaganso/simple_polygon_kernel/
- https://github.com/morluto/jacobian/issues/974
- https://github.com/timschmidt/csgrs

**Gap Analysis**: Academic kernel implementations are CLI-only and often fail on large coordinate magnitudes or ±π parallel half-planes. This workbench hardens the O(n log n) deque solver and pairs it with an interactive polygon-dragging inspector.

## Key Verified Results

- Verified on convex polygons, star-shaped non-convex polygons, empty-kernel spiral polygons, large-scale (`1e8`) coordinates, and `±π` parallel half-planes.
- **4/4 Python unit tests passing** + `node --check web/app.js` PASS.

## V0–V3 Iteration Summary

- **V0**: Registered slot `P13` on `lab/coordination` after zero-overlap check against 448 historical projects.
- **V1**: Implemented complete runnable core, test suite, and initial benchmark/UI assets.
- **V2**: Independent adversarial review (1 independent systems & interactive QA reviewer (R5)) followed by targeted fixes: Replaced hardcoded `bbox=1e6` with dynamic coordinate-scaled bounding box (`max(1e6, 10 * max_abs_coord)`), fixed ±π wrap-around parallel half-plane deduplication, and mapped CSS-to-canvas pointer coordinates cleanly via `getBoundingClientRect()` scaling.
- **V3**: Re-verified all automated tests (and visual charts for exploration tracks), finalized metadata, review logs, and catalog indexing.

## How to Run Tests

```bash
python3 -m unittest discover -s tests -v
```
