# P13 · SVG Weighted Voronoi Stippling Studio (Lloyd Relaxation)

- **Batch**: `20261230-g3c9` | **Category**: `D` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Interactive / Systems / AI
- **Independent Review**: 1 independent reviewer (Interactive/Systems Audit)
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Overview
Interactive density-weighted Lloyd relaxation stippling studio with procedural density maps, real-time CVT energy readout, and downloadable vector SVG export.

## Core Mechanism
Weighted Centroidal Voronoi Tessellation (CVT) relaxation engine (`src/lloyd_engine.js`) with stranded-stipple rescue and accurate post-step energy computation.

## Key Results & Verification
Node.js regression suite verifies monotonic CVT energy descent, zero-weight stipple rescue, valid SVG export, and safe stride guards.

## Quick Start & Tests
```bash
# Run tests
node tests/test_lloyd_engine.js
```
Entry point: `index.html`

## Verified References
- https://github.com/d3/d3-delaunay
- https://observablehq.com/@mbostock/voronoi-stippling
- https://github.com/evil-mad/stipplegen

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
