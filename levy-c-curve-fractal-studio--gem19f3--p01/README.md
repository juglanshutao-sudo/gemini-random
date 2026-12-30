# Lévy C-Curve L-System 连续分形曲线工作室

- **项目 ID**：`levy-c-curve-fractal-studio--gem19f3--p01`
- **所属批次**：`20261230-gem-19f3`（槽位 `P01`）
- **类别**：`A` — 分形几何与数学可视化
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`

## 项目简介

基于 +45° 旋转与 1/√2 尺度因子的 Lévy C-Curve 连续分形交互工作室，支持 0–14 阶（最高 16,384 段）、生长动画、多色相渐变、弧长/维数统计与 PNG 导出。

## 使用与验证

在浏览器中直接打开 `index.html`，调节阶数（0–14）、播放生长动画或导出 PNG。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1（PASS / 1 MINOR）：中点旋转公式、纵轴翻转与边界框缩放均精确无误；建议在拖动阶数/进度滑块时自动取消正在运行的生长动画并同步按钮文案。
- **V3**：新增 stopAnim() 在 rebuild() 与手动拖动进度条时自动停止动画并重置按钮标签，通过 Node.js vm.Script 语法复验。

## 权威参照（≥3）

- [Paul Lévy (1938) / Lévy C Curve — Wolfram MathWorld](https://mathworld.wolfram.com/LevyFractal.html)
- [Prusinkiewicz & Lindenmayer (1990) — The Algorithmic Beauty of Plants](http://algorithmicbotany.org/papers/#abop)
- [MDN CanvasRenderingContext2D API Reference](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D)
