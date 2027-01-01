# 切瓦三等分摆线 (Cycloid of Ceva) 交互几何工作室

- **项目编号**：`cycloid-ceva-trisectrix-studio--gem82e7--p01`
- **所属批次**：`20270101-gem-82e7`（槽位 `P01`，类别 `A`）
- **入口文件**：`index.html`
- **独立评审人数**：1

## 简介

纯前端交互式切瓦三等分摆线 r(θ) = a(1 + 2cos2θ) 几何工作室，实时核验极坐标/笛卡尔隐式方程残差（maxRes ≤ 2.73e-12）、解析面积与数值积分误差（areaErr ≤ 1.35e-15）、解析曲率与数值曲率对比（|κ_ana−κ_num| ≤ 4.20e-7）及任意角三等分作图演示。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：独立评审 Reviewer-A 判定 PASS（a=0.7/1.0/1.3 三组参数下 maxRes ≤ 2.73e-12、areaErr ≤ 1.35e-15、曲率误差 ≤ 4.20e-7），零缺陷通过复验。

## 参考资料

- [MathWorld — Cycloid of Ceva](https://mathworld.wolfram.com/CycloidofCeva.html)
- [2D Curves (Robert Ferréol) — Cycloid of Ceva](https://mathcurve.com/courbes2d.gb/ceva/ceva.shtml)
- [MacTutor History of Mathematics — Trisecting an Angle](https://mathshistory.st-andrews.ac.uk/HistTopics/Trisecting_an_angle/)
