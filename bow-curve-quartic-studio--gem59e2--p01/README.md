# Bow Curve 弓形四次代数曲线解析与曲率工作室

- **项目 ID**：`bow-curve-quartic-studio--gem59e2--p01`
- **所属批次**：`20261231-gem-59e2`（P01）
- **分类**：A · 经典代数曲线与微分几何交互工作室
- **入口文件**：`index.html`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

离线交互式解析与可视化经典四次代数曲线 Bow Curve（x⁴ - a(x²y - y³) = 0），支持尺度参数 a 与高度探针 y₀ 实时调节、双瓣解析分支求解、隐式解析曲率计算、原点奇点与波峰 (±a/(2√2), a/4) 标注，以及 Simpson 闭合面积数值积分（area/a² = 0.07618964，全曲线残差 |F| ≤ 3.55e-15）。

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：独立评审员 A 审核 PASS_WITH_FIXES：验证波峰坐标与残差精度无误，建议将 `implicitCurvature` 的中心差分改为精确解析偏导并使画布缩放 `scale` 随 `a` 自适应。
- **V3**：将 `implicitCurvature` 替换为精确解析偏导（Fx, Fy, Fxx, Fyy, Fxy），画布 `scale` 改为随 `a` 自适应；Node VM 复验波峰曲率 κ=8.000000，全曲线残差 ≤ 3.55e-15。

## 权威参照（≥ 3 项）

- [MathWorld — Bow Curve (Quartic Algebraic Curve)](https://mathworld.wolfram.com/Bow.html)
- [MacTutor History of Mathematics — Famous Curves Index](https://mathshistory.st-andrews.ac.uk/Curves/)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover Publications](https://archive.org/details/catalogofspecial0000lawr)
