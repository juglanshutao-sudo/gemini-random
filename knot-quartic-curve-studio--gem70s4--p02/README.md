# P02 · Knot Quartic 纽结四次代数曲线二重点与实分支交互工作室

- **项目 ID**：`knot-quartic-curve-studio--gem70s4--p02`
- **所属批次**：`20261231-gem-70s4`（阶段 `V3` · 状态 `已完成`）
- **分类**：A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否

## 项目概述

纯前端零依赖 Knot Quartic 四次代数曲线（(x² − a²)² = a·y²·(3a + 2y)）交互工作室，实时求解各 y 截面上的 4 个实分支 x 坐标并精确标注全部三个二重点 (±a, 0) 与 (0, −a)。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,104 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 NEEDS_FIX：指出隐式方程 F(x,y)=(x²−a²)²−a·y²(3a+2y) 的第三个二重点满足 F=Fx=Fy=0，应为 (0, −a) 而非误写的 (0, a/2)。
- **V3**：修正副标题说明与 Canvas 奇点绘制坐标为 [0, -a]，并在 Node 环境下对 a=1.3 验证 (±a, 0) 与 (0, −a) 均满足 |F|,|Fx|,|Fy| < 1e-12。

## 权威参考参照

- [MathWorld — Knot Curve (Weisstein, E. W.)](https://mathworld.wolfram.com/KnotCurve.html)
- [Mathcurve — Knot Curve / Courbe du nœud (Robert Ferréol)](https://mathcurve.com/courbes2d.gb/noeud/noeud.shtml)
- [Lockwood, E. H. (1961) — A Book of Curves, Cambridge University Press](https://doi.org/10.1017/CBO9780511569340)
