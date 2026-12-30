# Font Glyph Bezier Outline & Signed Distance Field (SDF) Studio

- **批次 / 槽位**: `20261230-g11q` / `P13`
- **类别 / 标签**: `D` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive 2D vector glyph Signed Distance Field (SDF) generator supporting line, quadratic, and cubic Bezier contours with even-odd winding parity and dense polygonal flattening.

## 核心机制

Line, quadratic, and cubic Bezier curve flattening (stepsPerCurve=24), exact point-to-segment distance, even-odd multi-contour parity (supporting glyph holes), and empty/degenerate contour validation.

## V2–V3 实测结果与验收结论

All V2 Node glyph SDF tests PASS including quadratic & cubic closed contour inside/outside SDF sign checks and empty/degenerate contour RangeError guards.

## V2 独立对抗评审整改摘要

- Added cubic Bezier support (evalCubicBezier) and raised default polygonal flattening to stepsPerCurve=24.
- Rejected empty contours or contours with <2 segments via RangeError instead of returning Infinity.

## 参考项目与文献

- https://steamcdn-a.akamaihd.net/apps/valve/2007/SIGGRAPH2007_AlphaTestedMagnification.pdf
- https://github.com/chlumsky/msdfgen
- https://cs.brown.edu/people/pfelzens/papers/dt-final.pdf
- https://theoryofcomputing.org/articles/v008a019/
