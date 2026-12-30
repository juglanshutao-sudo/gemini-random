# 笛卡尔叶形线、直角环索线与阿涅西女巫曲线工作室 (`P02`)

- **批次**：`20261230-gem-23d0` · **类别**：`A` (古典代数曲线交互可视化) · **入口**：`index.html`
- **独立评审数**：1 · **状态**：已完成 (`V3`)

## 简介

有理三次古典代数曲线交互实验室，支持笛卡尔叶形线、直角环索线与阿涅西女巫曲线，实时绘制渐近线、切线/法线、曲率 κ(t) 并验证解析与数值面积。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：独立评审 #1 验证三条曲线隐式方程残差 ≤2.84e-14，但发现阿涅西曲线在 t∈[-40,40] 截断导致面积相对误差 1.59%（MINOR）。
- **V3 修复与复验**：将阿涅西面积数值积分改为紧致化换元 t=tan(θ), θ∈(-π/2,π/2)，实测相对误差由 1.59e-2 降至 6.37e-6。

## 权威参照

- [Wolfram MathWorld — Folium of Descartes](https://mathworld.wolfram.com/FoliumofDescartes.html)
- [Wolfram MathWorld — Right Strophoid](https://mathworld.wolfram.com/RightStrophoid.html)
- [Wolfram MathWorld — Witch of Agnesi](https://mathworld.wolfram.com/WitchofAgnesi.html)
