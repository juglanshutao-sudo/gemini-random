# Spiric Section of Perseus 珀尔修斯四次环面截线交互工作室

- **项目 ID**：`spiric-section-perseus-quartic-studio--gem52x4--p01`
- **所属批次**：`20261231-gem-52x4`（槽位 `P01`）
- **类别**：A · 交互可视化与数学几何 / 混沌动力学
- **入口文件**：`index.html`
- **独立评审份数**：1（状态：已完成 V3）
## 项目概述

交互式探索古希腊几何学家 Perseus 四次环面截线 (r²-a²+c²+x²+y²)²=4r²(x²+c²)，涵盖普罗克洛斯马蹄、双分离卵形、纺锤环面嵌套与花生形拓扑分类，采用带中心符号判定的 Marching Squares 渲染与分段三角换元 Simpson 面积积分（c=0 双圆误差 1.18e-13%，马蹄误差 7.76e-10%）。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 1 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：采纳独立评审意见：对 r>a 且 c<r-a 的双分离卵形采用 [x_inner, x_max] 中点三角换元消除两端垂直切线奇点（c=0 对比精确解 2πa² 误差降至 1.18e-13%），补全纺锤环面 r<=a 嵌套双卵分类并加入 Marching Squares 鞍点 F(x_mid,y_mid) 消歧。

## 权威参照

- [Wolfram MathWorld — Spiric Section](https://mathworld.wolfram.com/SpiricSection.html)
- [MacTutor History of Mathematics — Spiric Sections](https://mathshistory.st-andrews.ac.uk/Curves/Spiric/)
- [Wikipedia — Spiric section](https://en.wikipedia.org/wiki/Spiric_section)
