# P01 — 椭圆垂足曲线 (Pedal Curve of Ellipse) 交互几何工作室

- **项目 ID**: `pedal-curve-ellipse-geometry-studio--gem87j2--p01`
- **批次**: `20270101-gem-87j2` | **分类**: `A` (交互几何与动力系统可视化实验室) | **状态**: `已完成 (V3)`
- **入口文件**: `index.html` | **独立评审**: `1 名`

## 概述

纯本地 HTML5 Canvas 交互几何实验室，实时绘制椭圆相对任意垂足点 P(p,q) 的垂足曲线、切线垂足正交构造与 Steiner 闭式面积定理核验（垂足正交残差 4.44e-16~1.33e-15，Steiner 闭式面积与 N=720 多边形鞋带积分相对误差 4.43e-5~9.02e-5）。

## 验证与 V3 迭代记录

- **实测验证**: 垂足正交残差 4.44e-16–1.33e-15；Steiner 面积公式与 N=720 数值积分相对误差 4.43e-5–9.02e-5。
- **V3 修复与复验**: 根据独立评审意见修正 numericPedalArea 注释为多边形鞋带公式 O(1/N²) 精度描述，并清理调试注释。

## 参考来源

- [Steiner, J. (1840) — Von dem Krümmungsschwerpunkte ebener Curven, J. Reine Angew. Math. 21](https://doi.org/10.1515/crll.1840.21.33)
- [Wolfram MathWorld — Ellipse Pedal Curve](https://mathworld.wolfram.com/EllipsePedalCurve.html)
- [Lockwood, E. H. (1961) — A Book of Curves, Cambridge University Press](https://doi.org/10.1017/CBO9780511569340)
