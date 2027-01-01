# P02 — 玑镂防伪外摆线花环 (Guilloché Epitrochoid Rosette) 交互工作室

- **项目 ID**: `guilloche-epitrochoid-rosette-studio--gem87j2--p02`
- **批次**: `20270101-gem-87j2` | **分类**: `A` (交互几何与动力系统可视化实验室) | **状态**: `已完成 (V3)`
- **入口文件**: `index.html` | **独立评审**: `1 名`

## 概述

纯本地 HTML5 Canvas 玑镂花环与防伪底纹几何实验室，支持实时调节基圆/滚圆半径、笔尖偏心距与多相位叠加，并内置解析导数与中心差分核验（误差 1.74e-10~1.64e-9）及格林公式有向面积核验（相对误差 9.47e-16~6.45e-15）。

## 验证与 V3 迭代记录

- **实测验证**: 解析导数 vs 中心差分误差 1.74e-10–1.64e-9；格林公式 N=2400 积分 vs 解析面积相对误差 9.47e-16–6.45e-15。
- **V3 修复与复验**: 经独立评审核验参数方程、解析导数与格林公式面积计算准确无误（Pass），保持单页零依赖交互体验。

## 参考来源

- [Wolfram MathWorld — Epitrochoid](https://mathworld.wolfram.com/Epitrochoid.html)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover Publications](https://archive.org/details/catalogofspecial0000lawr)
- [MacTutor History of Mathematics — Epitrochoid](https://mathshistory.st-andrews.ac.uk/Curves/Epitrochoid/)
