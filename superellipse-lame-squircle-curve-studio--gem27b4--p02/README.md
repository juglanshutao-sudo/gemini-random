# 超椭圆（Lamé Curve / Squircle）与 Gamma 精确面积工作室

- **项目 ID**：`superellipse-lame-squircle-curve-studio--gem27b4--p02`
- **所属批次**：`20261230-gem-27b4`（槽位 `P02`）
- **类别**：`A` — 交互式数学几何与计算美学可视化
- **当前阶段**：`V3`（已完成，独立评审数：1）
- **入口文件**：`index.html`

## 简介

交互式超椭圆 |x/a|^n + |y/b|^n = 1 几何工作室，内置 Lanczos Gamma 解析面积公式与 400 段复合辛普森数值求积实时比对，支持星形线（n=2/3）、菱形（n=1）、椭圆（n=2）与 Squircle（n=4）一键切换。

## 复现与验证

```bash
使用浏览器打开 index.html（离线零依赖）
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 1 名独立只读子智能体代码与方法学审计。
- **V3**：独立评审 #1 指出 1 个 MINOR（nRng step=0.05 导致 n=2/3 预设吸附至 0.65）；V3 已将步长细化至 0.0001 并精确保留 n=2/3。

## 权威参照（≥ 3 项）

- [Superellipse — Wikipedia](https://en.wikipedia.org/wiki/Superellipse)
- [Lanczos approximation — Wikipedia](https://en.wikipedia.org/wiki/Lanczos_approximation)
- [Weisstein, E. W. Superellipse — Wolfram MathWorld](https://mathworld.wolfram.com/Superellipse.html)
