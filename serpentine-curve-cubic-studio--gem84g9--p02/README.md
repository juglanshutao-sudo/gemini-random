# 蛇形三次代数曲线 (Serpentine Curve) 交互工作室

- **项目编号**：`serpentine-curve-cubic-studio--gem84g9--p02`
- **所属批次**：`20270101-gem-84g9`（槽位 `P02`，类别 `A`）
- **探索研发**：否 | **真实需求证据**：否 | **独立评审数**：1
- **入口文件**：`index.html`

## 简介

纯前端交互式牛顿蛇形三次曲线 y = a²bx / (x² + a²)（x²y + a²y − a²bx = 0）几何工作室，精确解析计算一阶/二阶导数、极值点 (±a, ±ab/2)、三处拐点 (0,0) 与 (±a√3, ±ab√3/4) 及定积分面积，支持实时切线/法线与渐近线对照。

## 运行与验证

直接在浏览器打开 `index.html` 即可交互调节参数 $a, b$ 并查看极值、拐点与积分结果。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审审查并形成结构化缺陷清单。
- **V3**：独立评审 Reviewer-A 复核极值点、三处拐点及定积分解析公式与数值探针完全一致，判定 PASS，无阻塞缺陷。

## 参考资料

- [MathWorld — Serpentine Curve](https://mathworld.wolfram.com/SerpentineCurve.html)
- [MacTutor History of Mathematics — Serpentine](https://mathshistory.st-andrews.ac.uk/Curves/Serpentine/)
- [2D Curves (Robert Ferréol) — Serpentine](https://mathcurve.com/courbes2d.gb/serpentine/serpentine.shtml)
