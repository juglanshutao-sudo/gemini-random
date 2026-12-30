# Torus Knot (p,q) 三维参数纽结与深度投影工作室

- **项目 ID**：`torus-knot-pq-projection-studio--gem18e5--p02`
- **所属批次**：`20261230-gem-18e5`（槽位 `P02`）
- **类别**：`A` — 分形几何与数学可视化
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`

## 项目简介

纯前端零依赖 (p,q) 环面纽结参数化渲染实验室，支持互质校验、交叉数/纽结分量提示、按 Z 深度排序的画家算法管线渲染及鼠标拖拽 3D 旋转。

## 使用与验证

在浏览器中打开 `index.html`，调节 p/q 整数参数、环面半径比与拖拽画布观察三维交叉与深度遮挡效果。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1（PASS）：参数方程、欧几里得 gcd(p,q) 分量判定、Z-sort 画家算法管线遮挡与拖拽旋转逻辑均正确无缺陷。
- **V3**：保留 V1 通过评审的稳定实现，完成元数据、权威参照与语法复验。

## 权威参照（≥3）

- [Torus Knot — Wolfram MathWorld](https://mathworld.wolfram.com/TorusKnot.html)
- [Colin Adams — The Knot Book (AMS)](https://bookstore.ams.org/mbk-24)
- [HTML5 Canvas 3D Projection Techniques — MDN](https://developer.mozilla.org/en-US/docs/Web/API/Canvas_API)
