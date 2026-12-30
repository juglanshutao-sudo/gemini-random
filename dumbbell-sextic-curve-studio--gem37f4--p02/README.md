# Dumbbell Curve 哑铃六次曲线解析面积与极值工作室

- **项目 ID**：`dumbbell-sextic-curve-studio--gem37f4--p02`
- **所属批次**：`20261231-gem-37f4`（槽位 `P02`，类别 `A` — 交互数学曲线与混沌动力学可视化）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`index.html`
- **独立评审**：1 名独立只读评审员

## 项目简介
可视化六次曲线 a⁴y²=x⁴(a²−x²)，给出解析总面积 (π/4)a²（a=1 时 0.78539816，4000 步中点积分相对误差 4.90e-06）与四个极值点 (±√(2/3)a, ±2√3/9·a)。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审 PASS：解析公式、极值点与中点数值积分误差（2.98e-05 @ N=1200）全部验证无误，代码通过 Node vm.Script 校验。

## 权威参照
- [Wolfram MathWorld — Dumbbell Curve](https://mathworld.wolfram.com/DumbbellCurve.html)
- [Mathcurve — Courbe haltère (Dumbbell Curve)](https://mathcurve.com/courbes2d.gb/haltere/haltere.shtml)
- [Wikipedia — Sextic curve](https://en.wikipedia.org/wiki/Sextic_curve)
