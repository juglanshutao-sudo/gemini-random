# Chladni Nodal Plate Pattern & Marching-Squares SVG Loom

- **批次 / 槽位**: `20261230-g9k4` / `P12`
- **类别 / 标签**: `B` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive square-plate Chladni nodal figure studio with exact saddle-disambiguated Marching Squares contour extraction and sanitized SVG export.

## 核心机制

Eigenmode superposition cos(n*pi*x)cos(m*pi*y) +/- cos(m*pi*x)cos(n*pi*y), corrected Marching Squares saddle disambiguation, EPS=1e-9 exact-zero tie-break, zero-length segment filter, and SVG attribute sanitization.

## V2–V3 实测结果与验收结论

All V2 Chladni Marching-Squares tests pass including saddle topology verification, exact-zero tie-break, and SVG stroke sanitization.

## V2 独立对抗评审整改摘要

- Swapped inverted Marching Squares saddle disambiguation branches and added EPS=1e-9 exact-zero tie-break.
- Filtered degenerate zero-length segments, added finite parameter guards, and sanitized SVG stroke attributes.

## 参考项目与文献

- https://github.com/d3/d3-contour
- https://github.com/hilbertcube/Chladni-Patterns-Generator
- https://github.com/rolandblok/FastMarchingTopoPlot
- https://uwaterloo.ca/computational-mathematics/sites/default/files/uploads/documents/linqi_shao_report_pdf_1.pdf
