# Spirograph Hypotrochoid & Guilloché Parametric Loom

- **批次 / 槽位**: `20261230-g8m3` / `P12`
- **类别 / 标签**: `B` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive hypotrochoid/epitrochoid guilloché pattern generator and SVG exporter with exact rational closure periods and rigid-body phase rotation.

## 核心机制

Exact 10^4 rational scaling for gcd closure period eliminating decimal gaps/NaN, true rigid-body rotation phase, and nullish coalescing (??) SVG attribute defaults.

## V2–V3 实测结果与验收结论

All Node ESM geometry and SVG export tests pass with exact closure on decimal gear ratios.

## V2 独立对抗评审整改摘要

- Added exact rational scaling (10^4) to eliminate decimal closure gaps and NaN periods.
- Fixed phase parameter to apply true rigid-body rotation and used ?? nullish coalescing in SVG export.

## 参考项目与文献

- https://github.com/prabinpebam/guilloche
- https://github.com/Khongchai/web-spirograph
- https://github.com/notpeter/spiroj
- https://github.com/seedcode/SpirographN
