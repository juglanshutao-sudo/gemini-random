# Kochanek-Bartels (TCB) 三次 Hermite 样条互动调参工作室

- **槽位 / 批次**: `P13` / `20261230-g18x`
- **分类**: `D` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `web/index.html`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `blocked_by_sandbox_chromium_zygote`）

## 简介

可视化编辑控制点并实时调整 Tension (T)、Continuity (C)、Bias (B) 三参数的 Kochanek-Bartels 样条工作室，直观展示切向量进/出分支、C1 连续性破坏与过冲变化。

## 核心机制

严格按 Kochanek-Bartels 经典公式计算每节点入/出切向量并代入三次 Hermite 基函数求值，支持闭环与开环曲线切换。

## V2–V3 实测结果与验收结论

V2 单元测试与 `node --check web/app.js` 全部通过，验证 T=C=B=0 精确退化为 Catmull-Rom 样条且插值通过全部控制点。无头 Chromium 受沙盒 zygote 限制。

## V2 独立对抗评审整改摘要

- 补齐控制点少于 2 个及 t 越界参数的边界防护。
- 强化进/出切向量可视化开关与控制点拖拽体验。

## 参考项目与文献

- https://www.engr.colostate.edu/ECE455/Readings/TCB.pdf
- https://en.wikipedia.org/wiki/Kochanek%E2%80%93Bartels_spline
- https://en.wikipedia.org/wiki/Cubic_Hermite_spline
