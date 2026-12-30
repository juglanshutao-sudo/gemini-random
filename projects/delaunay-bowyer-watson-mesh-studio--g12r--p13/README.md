# Bowyer-Watson Delaunay Triangulation Mesh Studio

- **批次 / 槽位**: `20261230-g12r` / `P13`
- **类别 / 标签**: `D` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/Visual/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive Bowyer-Watson incremental Delaunay triangulation studio with coordinate normalization, scale-relative circumcircle predicates, duplicate-point deduplication, and empty-circumcircle invariant verification.

## 核心机制

Bounding-box normalization into [-1, 1] before super-triangle construction, scale-relative circumcircle tolerance (r2 * (1 - 1e-10)), coincident point deduplication reporting duplicatesRemoved, and click-to-add interactive SVG mesh UI.

## V2–V3 实测结果与验收结论

Node ESM V2 tests PASS: small-scale 1e-5 coordinates triangulate into 3 valid Delaunay triangles (passing empty-circumcircle invariant), and coincident duplicate points are cleanly deduplicated.

## V2 独立对抗评审整改摘要

- Normalized input coordinates into [-1, 1] and switched to scale-relative circumcircle tolerances, fixing small-scale (1e-5) interior-point loss.
- Added scale-relative duplicate point deduplication returning duplicatesRemoved and upgraded index.html to interactive click-to-insert SVG with live invariant badge.

## 参考项目与文献

- https://academic.oup.com/comjnl/article-pdf/24/2/162/967239/240162.pdf
- https://academic.oup.com/comjnl/article-abstract/24/2/167/338200
- https://doc.cgal.org/latest/Triangulation_2/index.html
- https://mapbox.github.io/delaunator/
- https://github.com/mapbox/delaunator
