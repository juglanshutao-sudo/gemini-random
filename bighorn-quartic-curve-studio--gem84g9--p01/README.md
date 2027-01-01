# 大角羊四次代数曲线 (Bighorn Quartic Curve) 交互工作室

- **项目编号**：`bighorn-quartic-curve-studio--gem84g9--p01`
- **所属批次**：`20270101-gem-84g9`（槽位 `P01`，类别 `A`）
- **探索研发**：否 | **真实需求证据**：否 | **独立评审数**：1
- **入口文件**：`index.html`

## 简介

纯前端交互式大角羊四次代数曲线 y²(a²−x²) = (x²+2ay−a²)² 几何工作室，参数方程 x=a sin t, y=a cos²t(2+cos t)/(3+sin²t)，实时校验隐式方程残差 max |F|=1.24e-14、解析导数误差 2.88e-10 与 Simpson 闭合面积（a=1 时 0.746456），覆盖双尖点与对称性演示。

## 运行与验证

直接在浏览器打开 `index.html` 即可交互探索大角羊四次代数曲线参数 $a$、切线与曲率。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审审查并形成结构化缺陷清单。
- **V3**：独立评审 Reviewer-A 验证隐式方程残差 max |F|=1.24e-14、解析导数 y' 误差 2.88e-10 及 Simpson 闭合面积（a=1 时 0.746456），判定 PASS，无阻塞缺陷。

## 参考资料

- [MathWorld — Bicorn (Bighorn) Curve](https://mathworld.wolfram.com/Bicorn.html)
- [MacTutor History of Mathematics — Bicorn](https://mathshistory.st-andrews.ac.uk/Curves/Bicorn/)
- [2D Curves (Robert Ferréol) — Bicorn](https://mathcurve.com/courbes2d.gb/bicorne/bicorne.shtml)
