# 牛顿蛇形三次曲线（Serpentine Curve）三点共线拐点与解析积分工作室

- **项目编号**：`serpentine-newton-cubic-curve-studio--gem31f8--p01`（Batch `20261230-gem-31f8` / `P01`）
- **类别**：`A` — 交互式数学几何与物理视觉实验室
- **状态**：`已完成 (V3)` | **入口**：`index.html`
- **独立评审**：1 名只读独立子智能体评审

## 简介
基于牛顿 1701 年《三次曲线枚举》的蛇形曲线 y=(a*b*x)/(x^2+a^2) 交互实验室，实时验证极值点 (±a, ±b/2)、三点共线拐点 (0,0) 与 (±a√3, ±b√3/4)（斜率 b/4a）、水平渐近线 y=0 及精确对数积分面积 vs Simpson 数值积分（误差 < 2e-9）。

## 真实验证记录
- `Node vm.Script OK; Simpson vs exactArea diff = 1.13e-9; y''(a*sqrt(3)) = -2.22e-8`

## V0–V3 迭代日志
- V0: 完成蛇形曲线极值、三拐点共线性与解析面积公式推导及立项登记。
- V1: 实现 Canvas 交互渲染、参数滑块与 200 步 Simpson 数值积分对照，通过 Node vm.Script 语法校验。
- V2: 独立评审员 #1 验证极值/拐点/积分误差 1.13e-9，指出窄屏画布纵横比拉伸与水平渐近线标注不足。
- V3: 修复 CSS aspect-ratio: 760/540 响应式缩放并添加 x 轴水平渐近线 y=0 标注，复验 Node 语法通过。

## 权威参照
- Isaac Newton, Enumeratio Linearum Tertii Ordinis (1704)
- Wolfram MathWorld: Serpentine Curve (https://mathworld.wolfram.com/SerpentineCurve.html)
- J. Dennis Lawrence, A Catalog of Special Plane Curves, Dover Publications (1972)
