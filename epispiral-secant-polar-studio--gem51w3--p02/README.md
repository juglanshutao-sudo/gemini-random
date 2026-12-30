# Epispiral 正割极坐标外螺线交互工作室

- **批次 / 槽位**：`20261231-gem-51w3` / `P02`
- **类别**：A · 交互可视化与数学几何 / 混沌动力学
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`index.html`

## 简介
交互式绘制玫瑰线 r=a·cos(nθ) 关于反演圆 r=a 的反演曲线 r=a·sec(nθ)，实时展示支数规律（奇 n 偶 2n）并对比顶点解析曲率 κ(0)=|1-n²|/a 与中心差分数值曲率。

## V3 独立评审修复与复验
修复独立评审 #1 检出的渲染与文案不一致：为对偶玫瑰线启用 ctx.setLineDash([6,4]) 虚线样式并在绘制外螺线前重置实线。

## 权威参照
- [Wolfram MathWorld — Epispiral](https://mathworld.wolfram.com/Epispiral.html)
- [MacTutor History of Mathematics — Epispiral](https://mathshistory.st-andrews.ac.uk/Curves/Epispiral/)
- [2D Curves — Epispiral](https://www.2dcurves.com/spiral/spirale.html)
