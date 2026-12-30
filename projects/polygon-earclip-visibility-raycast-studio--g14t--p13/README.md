# 二维多边形耳切三角剖分与可见性多边形光追工作室

- **批次 / 槽位**: `20261230-g14t` / `P13`
- **类别 / 标签**: `D` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/Visual/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

面向图形学与关卡编辑的二维计算几何交互工作室，实时演示凹多边形耳切法（Ear Clipping）三角剖分与 360° 极角扫描可见性多边形（Visibility Polygon）光线投射，支持鼠标拖动光源、点击新增矩形障碍物与耳切网格切换。

## 核心机制

耳切器预处理自动剥离共线冗余顶点并强制逆时针（CCW）绕序；可见性光追在障碍物顶点极角偏移 ±1e-4 时执行 `atan2` 环绕归一排序，并验证三角剖分总面积与鞋带公式精确一致。

## V2–V3 实测结果与验收结论

全部 V2 计算几何单测 PASS：覆盖含共线顶点多边形耳切面积守恒、顺时针输入自动反转 CCW、`atan2` ±π 接缝处可见性多边形连续性及障碍物遮挡精度验证；HTML 前端新增点击放置障碍物交互。

## V2 独立对抗评审整改摘要

- 在耳切三角剖分前新增共线冗余顶点剥离（strip collinear）与顺时针自动转逆时针（ensure_ccw），消除退化边卡死。
- 修复可见性光追在极角 ±π 边界处的排序断裂问题，并在前端工作室加入点击画布动态新增障碍物功能。

## 参考项目与文献

- https://www.geometrictools.com/Documentation/TriangulationByEarClipping.pdf
- https://github.com/mapbox/earcut
- https://www.redblobgames.com/articles/visibility/
- https://doc.cgal.org/latest/Visibility_2/index.html
