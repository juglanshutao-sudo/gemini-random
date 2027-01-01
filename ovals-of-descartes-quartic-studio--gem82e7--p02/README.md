# 笛卡尔卵形线 (Ovals of Descartes) 四次光学曲线工作室

- **项目编号**：`ovals-of-descartes-quartic-studio--gem82e7--p02`
- **所属批次**：`20270101-gem-82e7`（槽位 `P02`，类别 `A`）
- **入口文件**：`index.html`
- **独立评审人数**：1

## 简介

纯前端交互式笛卡尔卵形线 r₁ + m·r₂ = a（双焦折射折射率 m 光学曲面）四次代数曲线工作室，支持单卵、嵌套双卵、帕斯卡蜗线与椭圆退化特例，实时计算双分支极坐标解析解与隐式四次残差。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-A 检出「双卵」预设 (1.5, 2.2, 1.0) 因 A·C<0 仅存在单分支 → V3 已修正为严格满足 m<1 且 a>c>mc 的嵌套双卵参数 (m=0.6, a=1.8, c=1.2)，Node VM 复验内外双分支全 360° 闭合。

## 参考资料

- [MathWorld — Cartesian Ovals](https://mathworld.wolfram.com/CartesianOvals.html)
- [2D Curves (Robert Ferréol) — Ovals of Descartes](https://mathcurve.com/courbes2d.gb/descartes/descartes.shtml)
- [Wikipedia — Cartesian Oval & Optical Refraction](https://en.wikipedia.org/wiki/Cartesian_oval)
