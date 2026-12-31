# P02 · Keratoid Cusp 角尖点三次代数曲线分支与曲率交互工作室

- **项目 ID**：`keratoid-cusp-cubic-curve-studio--gem69r3--p02`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**：`index.html`
- **独立评审人数**：1

## 简介

纯前端零依赖 Keratoid Cusp（角尖点）曲线 (y - c x²)² = b² x³ 参数化交互工作室，同屏绘制参考抛物线 y = c x² 与双分支尖点演化，实时比对 Simpson 与梯形弧长数值积分及隐式方程残差。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS WITH NOTES：数学公式与弧长核验准确，但指出固定像素缩放 scale=140 在高参数预设下会导致曲线末端超出 660×520 画布裁切。
- **V3**：在 draw() 中引入动态包围盒自适应缩放（遍历 t∈[-1.35,1.35] 计算 maxX/maxY 并取 Math.min(140, 0.72W/maxX, 0.44H/maxY)），确保全参数组合完整落入可视区域。

## 参考资料

- [MathWorld — Keratoid Cusp (Weisstein, E. W.)](https://mathworld.wolfram.com/KeratoidCusp.html)
- [Mathcurve — Cusp / Point de Rebroussement de Première Espèce](https://mathcurve.com/courbes2d.gb/rebroussement/rebroussement.shtml)
- [Bruce, J. W. & Giblin, P. J. (1992) — Curves and Singularities, Cambridge University Press](https://doi.org/10.1017/CBO9781139172615)
