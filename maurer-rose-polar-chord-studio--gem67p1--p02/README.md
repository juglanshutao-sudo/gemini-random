# Maurer Rose 毛雷尔玫瑰极坐标弦多边形与面积积分工作室

- **项目编号**：`maurer-rose-polar-chord-studio--gem67p1--p02`（20261231-gem-67p1 / P02）
- **分类**：A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目简介

纯前端交互式 Maurer Rose（Peter Maurer, 1987）极坐标弦多边形工作室，同步绘制 360 段连接弦与底层连续玫瑰线 r=sin(nθ)，实时计算花瓣奇偶定理、独立极角步数 360/gcd(360,d)、去重后独立笛卡尔顶点数、弦总长与 Simpson 数值面积对比。

## 实测验证指标

- 支持任意 `(n, d)` 交互调节与经典预设（`n=6, d=71°` 等）
- 同时展示 `360/gcd(360,d)` 极角步数与去重笛卡尔顶点数

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS_WITH_MINOR：核验花瓣奇偶定理与玫瑰线面积公式准确，指出原指标标签「独立顶点数」实际统计的是极角步数 360/gcd(360,d) 而未扣除重合原点。
- **V3**：将标签修正为「独立极角步数 (360/gcd)」并新增按 1e-6 精度去重统计的「独立笛卡尔顶点」实时计数，Node VM 复验通过。

## 权威参考资料

- [Maurer, P. M. (1987) — A Rose is a Rose..., The American Mathematical Monthly 94(7), 631–645](https://doi.org/10.1080/00029890.1987.12000699)
- [MathWorld — Rose Curve (Weisstein, E. W.)](https://mathworld.wolfram.com/RoseCurve.html)
- [Wikipedia — Maurer Rose](https://en.wikipedia.org/wiki/Maurer_rose)
