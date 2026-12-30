# Pixel Art Marching-Contour & RDP SVG Vectorizer

- **批次 / 槽位**: `20261230-g10p` / `P13`
- **类别 / 标签**: `D` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive pixel-art-to-SVG vectorizer extracting exact boundary contours per color layer, resolving diagonal-pinch ambiguities cleanly, and simplifying paths with Ramer-Douglas-Peucker.

## 核心机制

Directed boundary-edge tracing with right-turn outgoing edge selection eliminating diagonal-pinch figure-8 loops, RDP polygon simplification, and rectangular non-ragged grid + scale > 0 validation.

## V2–V3 实测结果与验收结论

All Node ESM vectorizer tests pass: 2x2 checkerboard diagonal-pinch splits cleanly into two non-self-intersecting loops; ragged grid and non-positive scale rejected.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER diagonal-pinch figure-8 loop defect using right-turn outgoing edge selection at degree-4 vertices.
- Added package.json ESM manifest and rectangular non-ragged grid + scale > 0 guards.

## 参考项目与文献

- https://potrace.sourceforge.net/potrace.pdf
- https://github.com/jankovicsandras/imagetracerjs
- https://github.com/ValentinFrancois/pixels2svg
- https://en.wikipedia.org/wiki/Ramer%E2%80%93Douglas%E2%80%93Peucker_algorithm
