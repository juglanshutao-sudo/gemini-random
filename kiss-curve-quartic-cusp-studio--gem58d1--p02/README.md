# Kiss Curve 亲吻六次尖点曲线参数与隐式解析工作室

- **项目 ID**：`kiss-curve-quartic-cusp-studio--gem58d1--p02`
- **所属批次**：`20261231-gem-58d1`（槽位 `P02`）
- **分类**：A · 交互式数学曲线与低维混沌动力系统工作室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`1`

## 项目简介

纯前端交互式代数尖点曲线工作室，实时绘制亲吻曲线 x = a·cos(t), y = b·sin³(t) ⇔ a⁶y² = b²(a²−x²)³（注：目录标识沿用历史登记名 quartic，数学上该方程为六次 sextic 代数曲线，页面标题与推导均已明确标注“六次”），内置隐式残差（最大 8.53e-14）与解析总面积 3πab/4（数值相对误差 1.26e-16）双校验。

## 实测与验收结果

- 隐式方程 `a⁶y² - b²(a²-x²)³` 最大残差 `8.53e-14`；解析面积 `3πab/4` 相对误差 `1.26e-16`。

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 审核 WARN：隐式残差 8.53e-14 与解析面积 3πab/4（相对误差 1.26e-16）完全正确；提示目录 slug 中含 quartic 而曲线实际为六次（sextic），HTML 标题已正确标注“六次”。
- **V3**：采纳评审员 A 意见：保留已登记目录名以维持协调账本一致，并在 project.json 与 README.md 中明确说明 a⁶y² = b²(a²−x²)³ 为六次（sextic）代数曲线，完成复检归档。

## 权威参照（≥ 3 项）

- [Wolfram MathWorld — Kiss Curve](https://mathworld.wolfram.com/KissCurve.html)
- [MathCurve — Kiss Curve (Courbe Baiser)](https://mathcurve.com/courbes2d.gb/baiser/baiser.shtml)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover Publications](https://archive.org/details/catalogofspecial0000lawr)
