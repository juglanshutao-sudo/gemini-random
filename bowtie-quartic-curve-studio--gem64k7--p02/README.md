# Bow Curve (Bowtie) 蝴蝶结四次曲线交互工作室

- **项目编号**：`bowtie-quartic-curve-studio--gem64k7--p02`
- **所属批次**：`20261231-gem-64k7`（槽位 `P02`）
- **分类**：A · 数学曲线、几何与物理动力交互工作室
- **状态**：已完成（V3）
- **入口文件**：`index.html`

## 项目概述

交互式四次代数蝴蝶结曲线 x⁴=a(x²y−y³) 工作室，采用有理参数化 x(t)=at(1−t²), y(t)=at²(1−t²)，实时绘制对称双环并对比 Green 定理精确面积 (8/105)a² 与 Simpson 数值积分（偏差 2.51e-14）。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS_WITH_FIXES：核验精确面积 (8/105)a² 与 Simpson 误差 2.51e-14 一致，指出 L61 残留草稿注释“? Wait: verify by Simpson!”且参数滑块被截断在 [-0.98, 0.98]。
- **V3**：已清理 L61 草稿注释为精确验证说明，并将有理参数 t 滑块范围扩展至完整闭区间 [-1.0, 1.0]。

## 参考资料

- [Wolfram MathWorld — Bow Curve](https://mathworld.wolfram.com/BowCurve.html)
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves, Dover Publications](https://archive.org/details/catalogofspecial0000lawr)
- [MDN Web Docs — Canvas API 2D Rendering Context](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D)
