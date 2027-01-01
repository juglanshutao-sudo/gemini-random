# 波西米亚穹顶 (Bohemian Dome) 四次代数曲面交互工作室

- **批次 / 槽位**：`20270101-gem-83f8` / `P02`
- **分类**：Cat A | **探索项目**：否 | **真实需求证据**：否 | **独立评审**：1 名
- **入口文件**：`index.html`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

纯前端交互式波西米亚穹顶四次平移曲面工作室，实时渲染参数网格 (x=a cos u, y=b cos v + a sin u, z=c sin v)、计算 64×64 二维数值表面积与精确四次隐式残差（a=b=c=1.8 时 area=107.7078, maxR=1.07e-14），并在 V3 引入自适应投影缩放防止大半径裁剪。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 1 名独立评审员开展代码、实验与安全审查。
- **V3**：独立评审 Reviewer-A 检出固定 120px 投影系数在 a=1.8, b=1.8 时导致画布边缘裁剪 → V3 改为基于 Math.max(a+b, c) 的自适应缩放，Node VM 复验大半径 (1.8, 1.8, 1.8) 表面积 107.7078、最大隐式残差 1.07e-14。

## 参考资料

- [MathWorld — Bohemian Dome](https://mathworld.wolfram.com/BohemianDome.html)
- [3D Curves & Surfaces (Robert Ferréol) — Bohemian Dome](https://mathcurve.com/surfaces.gb/boheme/boheme.shtml)
- [Encyclopedia of Mathematics — Quartic Surface](https://encyclopediaofmath.org/wiki/Quartic_surface)
