# Ceva's Trisectrix 塞瓦三等分角线极坐标交互与角三等分演示工作室

- **项目编号**：`trisectrix-ceva-cycloid-studio--gem65m8--p02`
- **所属批次**：`20261231-gem-65m8`（槽位 `P02`）
- **类别**：A · 数学曲线、几何可视化与非线性动力系统交互工作室
- **入口文件**：`index.html`
- **独立评审数**：1

## 项目简介

基于极坐标方程 r(θ) = a(1 + 2cos(2θ)) 与隐式方程 (x²+y²)³ = a²(3x²−y²)² 的 Ceva's Trisectrix 交互几何工作室，内置动态角三等分几何作图演示、三叶回环面积 3πa² 与原点极坐标曲率 κ=0.5774 实时计算。

## 实测验证结果

极坐标与隐式方程对齐精度达浮点机器精度；原点极坐标曲率 κ=0.5774；闭环总面积 3πa²。

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：核验隐式方程 (x²+y²)³=a²(3x²−y²)² 与极坐标 r=a(1+2cos2θ) 完全一致，角三等分几何构造误差达机器精度，原点曲率 κ=0.5774 与总面积 3πa² 验证通过。
- **V3**：完成最终端到端校验与文档完善，零依赖离线单页可直接在现代浏览器运行。

## 参考资料

- [MathWorld — Ceva's Trisectrix (Cycloid of Ceva)](https://mathworld.wolfram.com/CycloidofCeva.html)
- [Mathcurve — Cycloïde de Céva (Robert Ferréol)](https://mathcurve.com/courbes2d.gb/ceva/ceva.shtml)
- [Lockwood, E. H. (1961) — A Book of Curves, Cambridge University Press](https://doi.org/10.1017/CBO9780511569340)
