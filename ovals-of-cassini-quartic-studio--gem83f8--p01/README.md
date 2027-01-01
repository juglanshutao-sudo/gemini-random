# 卡西尼卵形线 (Ovals of Cassini) 四次代数曲线交互工作室

- **批次 / 槽位**：`20270101-gem-83f8` / `P01`
- **分类**：Cat A | **探索项目**：否 | **真实需求证据**：否 | **独立评审**：1 名
- **入口文件**：`index.html`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

纯前端交互式卡西尼卵形线 (x²+y²)² − 2a²(x²−y²) = b⁴ − a⁴ 几何工作室，覆盖双分离卵 (b<a)、伯努利双纽线 (b=a)、单连通凹腰 (a<b<a√2) 与凸卵 (b≥a√2) 四种拓扑分支，实时核验双焦点距离积 d₁·d₂=b²、隐式残差与曲率，并在 V3 支持双分支内/外支同屏探针与奇点未定义标识。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 1 名独立评审员开展代码、实验与安全审查。
- **V3**：独立评审 Reviewer-A 检出 b<a 双分支探针仅绘外支及双纽线原点奇点曲率返回 0.0000 → V3 已支持内/外双支同步渲染与指标输出（b=0.85, θ=0 实测 rs=[1.3124, 0.5268]），并在梯度平方 g²<1e-12 时返回 null 显示「奇点 (未定义)」，Node VM 复验通过。

## 参考资料

- [MathWorld — Cassini Ovals](https://mathworld.wolfram.com/CassiniOvals.html)
- [MacTutor History of Mathematics — Cassini Ovals](https://mathshistory.st-andrews.ac.uk/Curves/Cassinian/)
- [2D Curves (Robert Ferréol) — Cassini Oval](https://mathcurve.com/courbes2d.gb/cassini/cassini.shtml)
