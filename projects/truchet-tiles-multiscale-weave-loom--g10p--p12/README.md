# Multi-Scale Truchet Tiles & Quadtree Weave Loom

- **批次 / 槽位**: `20261230-g10p` / `P12`
- **类别 / 标签**: `B` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive generative multi-scale Truchet tile weaver with deterministic quadtree subdivision, seamless quarter-circle SVG arc export, and customizable palette/stroke controls.

## 核心机制

Deterministic PRNG quadtree tiling with geometrically verified SVG quarter-circle arc sweep flags across both orientations, plus strict size/splitProb parameter validation.

## V2–V3 实测结果与验收结论

All Node ESM multi-scale Truchet tests pass with verified orientation-0/1 SVG arc continuity, quadtree subdivision invariants, and input guards.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER orientation-0 bottom-right SVG arc sweep-flag (0 0 0 -> 0 0 1) restoring seamless tile continuity.
- Added package.json ESM manifest and size/splitProb input validation guards.

## 参考项目与文献

- http://www.archive.bridgesmathart.org/2018/bridges2018-39.pdf
- https://christophercarlson.com/portfolio/multi-scale-truchet-patterns/
- https://github.com/DRynne/Multiscale-Truchet
- https://github.com/evoluteur/truchet-tiles
