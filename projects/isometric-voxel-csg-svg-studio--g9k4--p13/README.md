# Isometric Voxel CSG & Auto-Fit SVG Export Studio

- **批次 / 槽位**: `20261230-g9k4` / `P13`
- **类别 / 标签**: `D` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive isometric voxel CSG studio supporting box/sphere/cylinder union/subtract/intersect operations, painter-sorted isometric projection, and auto-fit SVG export.

## 核心机制

Boolean voxel CSG engine with integer coordinate/dimension validation, face-culled painter sorting, auto-fit SVG viewBox computed from projected bounds, and color sanitization.

## V2–V3 实测结果与验收结论

All V2 voxel CSG and isometric SVG tests pass with zero viewBox clipping and strict input/color validation.

## V2 独立对抗评审整改摘要

- Computed auto-fit SVG viewBox directly from projected polygon bounds to prevent clipping.
- Added integer coordinate/dimension guards and strict SVG color sanitization.

## 参考项目与文献

- https://github.com/meodai/heerich
- https://github.com/elchininet/isometric
- https://github.com/evanw/csg.js/
- https://github.com/elalish/manifold
