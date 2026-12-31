# Poinsot 双曲螺线簇（sech / csch）解析面积与顶点曲率工作室

- **项目编号**：`poinsot-spiral-hyperbolic-studio--gem60f3--p02`（20261231-gem-60f3 · P02）
- **所属类别**：A · 经典代数/超越曲线交互几何工作室
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：已完成（V3）

## 项目简介

交互式可视化 Poinsot 双曲螺线 r(θ) = a·sech(kθ) 与 r(θ) = a·csch(kθ)，实现解析面积公式与复合辛普森数值积分实时比对（相对误差 1.28e-15～1.51e-14）以及顶点曲率 κ 精确求解（0.531250、0.625000、0.956944）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：独立评审员 A 评定 PASS：sech/csch 极坐标映射、解析面积与辛普森积分相对误差均达到双精度浮点极限（< 2e-14），三组预设顶点曲率全部精确匹配。
- **V3（修复复验）**：复验所有参数预设与数值积分边界，确认无溢出与回归问题，完成 V3 归档。

## 复验结果

Node VM 数值核验通过：辛普森积分与解析面积相对误差 1.28e-15～1.51e-14，顶点曲率 0.531250 / 0.625000 / 0.956944。（注：当前沙箱无 Headless Chromium。）

## 权威参照（≥3）

- [MathWorld — Poinsot's Spirals](https://mathworld.wolfram.com/PoinsotsSpirals.html)
- [Ferréol, R. — Encyclopédie des formes mathématiques remarquables: Poinsot Spiral](https://mathcurve.com/courbes2d.gb/poinsot/poinsot.shtml)
- [DLMF (NIST) — Hyperbolic Functions (Chapter 4)](https://dlmf.nist.gov/4.28)
