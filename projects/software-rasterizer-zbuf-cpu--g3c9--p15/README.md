# P15 · CPU Perspective-Correct Software Rasterizer & Z-Buffer

- **Batch**: `20261230-g3c9` | **Category**: `G` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Interactive / Systems / AI
- **Independent Review**: 1 independent reviewer (Interactive/Systems Audit)
- **Visual Verification**: `verified_via_view_file`

## Overview
Pure-Python/NumPy 3D software rasterizer implementing MVP transforms, perspective-correct barycentric interpolation, Blinn-Phong shading, backface culling, and Z-buffer depth maps.

## Core Mechanism
Collinear-safe `look_at()` camera matrix, explicit `cull_backfaces` toggle, perspective-correct attribute interpolation, and PNG color/depth buffer export.

## Key Results & Verification
Generates crisp `results/render_scene.png` and `results/zbuffer_depth.png` (visually verified via `view_file`) with 100% passing geometry/occlusion tests.

## Quick Start & Tests
```bash
# Run tests
python3 -m unittest discover -s tests -v
```
Entry point: `src/rasterizer.py`

## Verified References
- https://github.com/ssloy/tinyrenderer
- https://github.com/zauonlok/renderer
- https://www.scratchapixel.com/lessons/3d-basic-rendering/rasterization-practical-implementation//perspective-correct-interpolation-vertex-attributes.html

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
