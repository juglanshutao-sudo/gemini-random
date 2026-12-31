# Maclaurin Trisectrix (马克劳林三等分角线) 交互几何工作室

- **项目 ID**：`maclaurin-trisectrix-cubic-studio--gem77z2--p01`
- **所属批次**：`20270101-gem-77z2`（槽位 `P01`）
- **类别**：`A` — 交互几何与数学可视化
- **属性标签**：常规研发
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

基于 Maclaurin 三等分角线（x = a(t²-3)/(1+t²), y = at(t²-3)/(1+t²), x(x²+y²)=a(y²-3x²)）的交互几何工作室，实时渲染闭合环面积 3√3 a²、渐近线 x=a、曲率梳与几何三等分角构造演示。

## V0–V3 迭代记录

- **V0**：需求立项、架构设计与参照调研
- **V1**：核心功能/实验脚本与可视化原型实现
- **V2**：自动化单测/12种子基准实验、图表检查与独立评审
- **V3**：响应独立评审 Major 缺陷：修正二阶导数 y''(t) 分子系数（16→8，即 y''(t)=8at(t²-3)/(1+t²)³），复验解析曲率 κ(t) 与曲率梳精度无误。

## 权威参照（≥ 3）

- [Trisectrix of Maclaurin — Wolfram MathWorld](https://mathworld.wolfram.com/MaclaurinTrisectrix.html)
- [Trisectrix of Maclaurin — MacTutor History of Mathematics](https://mathshistory.st-andrews.ac.uk/Curves/Trisectrix/)
- [Lawrence, J. D. (1972) A Catalog of Special Plane Curves, Dover](https://archive.org/details/catalogofspecial0000lawr)
