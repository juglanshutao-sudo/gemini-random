# Tinkerbell Map 二维多项式奇异吸引子交互混沌实验室

- **项目 ID**：`tinkerbell-map-chaos-attractor-lab--gem77z2--p14`
- **所属批次**：`20270101-gem-77z2`（槽位 `P14`）
- **类别**：`D` — 非线性动力系统与混沌实验室
- **属性标签**：常规研发
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

基于经典 Tinkerbell 二维二次映射 x_{n+1}=x_n²-y_n²+ax_n+by_n, y_{n+1}=2x_ny_n+cx_n+dy_n 的交互混沌实验室，实时渲染经典 (0.9,-0.6013,2.0,0.5) 及两套有界变体吸引子并计算 Jacobian Benettin 最大 Lyapunov 指数（经典 λ₁=+0.20033）。

## V0–V3 迭代记录

- **V0**：需求立项、架构设计与参照调研
- **V1**：核心功能/实验脚本与可视化原型实现
- **V2**：自动化单测/12种子基准实验、图表检查与独立评审
- **V3**：响应独立评审 Major 缺陷：替换发散预设 b=-0.61 为严格有界吸引子预设 (a=0.88, b=-0.6013, c=2.0, d=0.50, λ₁=+0.13581)，并加入 `Number.isFinite` 逃逸保护守卫，复验全部 3 组预设稳定有界。

## 权威参照（≥ 3）

- [Tinkerbell Map — Wikipedia & Dynamical Systems Reference](https://en.wikipedia.org/wiki/Tinkerbell_map)
- [Nusse, H. E. & Yorke, J. A. (1998) Dynamics: Numerical Explorations — Springer](https://link.springer.com/book/10.1007/978-1-4612-0219-6)
- [Alligood, K. T., Sauer, T. D. & Yorke, J. A. — Chaos: An Introduction to Dynamical Systems](https://link.springer.com/book/10.1007/b97589)
