# Viviani's Window 维维亚尼球面窗空间曲线 3D 交互工作室

- **项目编号**：`viviani-window-space-curve-studio--gem64k7--p01`
- **所属批次**：`20261231-gem-64k7`（槽位 `P01`）
- **分类**：A · 数学曲线、几何与物理动力交互工作室
- **状态**：已完成（V3）
- **入口文件**：`index.html`

## 项目概述

交互式 3D 维维亚尼空间曲线（球面 x²+y²+z²=4a² 与圆柱 (x−a)²+y²=a² 交线）工作室，实时计算解析曲率 κ(t)、挠率 τ(t) 与完整弧长 L≈7.64039558·a。经核验 a=1 时 t=0 处 κ=1.0, τ=+0.75，t=180° 处 κ=√5≈2.236068, τ=0，与微分几何解析解一致。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS_WITH_FIXES：核验 Viviani 参数方程、曲率 κ(0)=1.0 / κ(π)=√5、挠率 τ(0)=+0.75 / τ(π)=0 及弧长 L=7.64039558·a 准确无误，建议完善文档与交互说明。
- **V3**：补齐项目元数据与技术文档，保留经解析与数值双重验证的 3D 投影与弧长/曲率/挠率实时读数。

## 参考资料

- [Wolfram MathWorld — Viviani's Curve](https://mathworld.wolfram.com/VivianisCurve.html)
- [do Carmo, M. P. (1976) — Differential Geometry of Curves and Surfaces, Prentice-Hall](https://archive.org/details/differentialgeom0000doca)
- [MDN Web Docs — Canvas API 2D Rendering Context](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D)
