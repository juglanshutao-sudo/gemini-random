# 勒洛多边形（Reuleaux Polygon）等宽曲线与外接正方形滚动工作室

- **项目 ID**：`reuleaux-polygon-constant-width-studio--gem27b4--p01`
- **所属批次**：`20261230-gem-27b4`（槽位 `P01`）
- **类别**：`A` — 交互式数学几何与计算美学可视化
- **当前阶段**：`V3`（已完成，独立评审数：1）
- **入口文件**：`index.html`

## 简介

离线交互式勒洛奇数多边形（n=3,5,7,9）等宽几何工作室，实时演示定宽多边形在固定正方形内无间隙旋转滚动，同步校验 Barbier 定理周长 πw 与 Blaschke-Lebesgue 精确解析面积。

## 复现与验证

```bash
使用浏览器打开 index.html（离线零依赖）
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 1 名独立只读子智能体代码与方法学审计。
- **V3**：独立评审 #1 PASS：勒洛奇数多边形弧心构造、Barbier 周长 πw 与解析面积公式全部精确，无缺陷。

## 权威参照（≥ 3 项）

- [Reuleaux polygon — Wikipedia](https://en.wikipedia.org/wiki/Reuleaux_polygon)
- [Barbier's theorem — Wikipedia](https://en.wikipedia.org/wiki/Barbier%27s_theorem)
- [Weisstein, E. W. Reuleaux Triangle — Wolfram MathWorld](https://mathworld.wolfram.com/ReuleauxTriangle.html)
