# Torpedo 鱼雷四次曲线极坐标与隐式解析工作室

- **项目编号**：`torpedo-quartic-curve-studio--gem57c9--p01`（批次 `20261231-gem-57c9` · 槽位 `P01`）
- **分类**：A · 交互式数学曲线与低维混沌动力系统工作室
- **阶段与状态**：`V3` · 已完成
- **独立评审**：1 名独立只读子智能体评审完成

## 简介

纯前端交互式四次代数曲线工作室，实时绘制鱼雷曲线 r = a·cos(θ)·cos(2θ) ⇔ (x²+y²)² = a·x·(x²−y²)，支持缩放参数 a 与游标角 θ 调节，内置隐式残差（最大 2.08e-17~3.55e-15）与解析总面积 πa²/8（Simpson 数值积分相对误差 ≤ 7.21e-16）双校验。

## 核心说明与复现

- 数学定义：`r(θ) = a·cos(θ)·cos(2θ)`，等价隐式四次方程 `(x² + y²)² = a·x·(x² − y²)`。
- 数值校验：隐式方程最大残差 `2.08e-17 ~ 3.55e-15`；总面积解析值 `πa²/8` 与 Simpson 积分相对误差 `≤ 7.21e-16`。
- 使用方式：直接在浏览器打开 `index.html`，拖动参数 `a` 与 `θ` 观察三叶鱼雷轮廓、焦点与残差面板。

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 1 名独立只读评审员审阅。
- **V3**：独立评审员 A 给出 PASS，确认极坐标/笛卡尔隐式恒等式残差与解析面积 πa²/8 精确吻合，完成代码复检与文档归档。

## 参考资料

- [MathCurve — Torpedo Curve (Courbe Torpille)](https://mathcurve.com/courbes2d.gb/torpille/torpille.shtml)
- [Wolfram MathWorld — Quartic Curve](https://mathworld.wolfram.com/QuarticCurve.html)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover Publications](https://archive.org/details/catalogofspecial0000lawr)
