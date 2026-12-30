# Sierpiński Arrowhead L-System 连续分形曲线工作室

- **项目 ID**：`sierpinski-arrowhead-curve-studio--gem18e5--p01`
- **所属批次**：`20261230-gem-18e5`（槽位 `P01`）
- **类别**：`A` — 分形几何与数学可视化
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`

## 项目简介

基于 60° L-System 重写规则（A→B-A-B, B→A+B+A）的 Sierpiński Arrowhead 连续分形曲线交互工作室，支持 1–8 阶深度、彩虹色映射、龟行动画步进与 PNG 导出。

## 使用与验证

在浏览器中直接打开 `index.html`，调节迭代阶数（1–8）、颜色模式与绘制进度滑块即可实时交互并导出 PNG。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1（MINOR）：L-System 展开逻辑与 Canvas 缩放无误，但奇数阶起始角使用 -Math.PI/3 导致奇数阶三角形基线在屏幕坐标系（Y 向下）下倾斜而非水平。
- **V3**：将奇数阶起始角修正为 +Math.PI/3，使所有奇偶阶次三角形底边均严格水平对齐，并通过 Node.js vm.Script 语法与坐标核验。

## 权威参照（≥3）

- [Prusinkiewicz & Lindenmayer (1990) — The Algorithmic Beauty of Plants](http://algorithmicbotany.org/papers/#abop)
- [Sierpiński Arrowhead Curve — Wolfram MathWorld](https://mathworld.wolfram.com/SierpinskiArrowheadCurve.html)
- [MDN CanvasRenderingContext2D API Reference](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D)
