# 圆渐开线齿轮廓线 (Involute of a Circle) 切线绳长与曲率交互工作室

- **项目编号**：`involute-circle-gear-tooth-studio--gem90m5--p02`（批次 `20270101-gem-90m5` · 槽位 `P02`）
- **分类**：A · 数学/几何/物理交互工作室
- **配额标签**：常规工程/研究项目
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审 1 次）

## 简介

交互式演示圆渐开线 r(t) = a(cos t + t sin t, sin t - t cos t) 与展开切线绳长 |PT|=at、解析弧长 ½at²、Simpson 数值弧长及解析曲率 1/(at) 与中心差分曲率对照。

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 1 份独立评审核查。
- **V3**：根据独立评审将固定像素比例 sc=48 改为基于最大极径 a·hypot(1, T) 的动态缩放，确保 a=1.6, t=5.5 rad 时完整齿廓与切线绳清晰可见。

## 权威参照

- [MathWorld — Circle Involute](https://mathworld.wolfram.com/CircleInvolute.html)
- [ISO 21771:2007 Gears — Cylindrical involute gears](https://www.iso.org/standard/35989.html)
- [F. L. Litvin & A. Fuentes, Gear Geometry and Applied Theory (Cambridge, 2004)](https://www.cambridge.org/core/books/gear-geometry-and-applied-theory/)
