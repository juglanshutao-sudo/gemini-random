# Lozi Map (1978) 分段线性二维混沌吸引子交互实验室

- **项目 ID**：`lozi-map-1978-piecewise-chaos-lab--gem77z2--p09`
- **所属批次**：`20270101-gem-77z2`（槽位 `P09`）
- **类别**：`D` — 非线性动力系统与混沌实验室
- **属性标签**：常规研发
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

基于 René Lozi (1978) 分段线性映射 x_{n+1} = 1 - a|x_n| + y_n, y_{n+1} = b x_n 的交互混沌实验室，实时绘制分段直线型奇异吸引子、Benettin 最大 Lyapunov 指数（a=1.4,b=0.3 时 λ₁=+0.19459；经典 a=1.7,b=0.5 时 λ₁=+0.47079）与参数预设对比。

## V0–V3 迭代记录

- **V0**：需求立项、架构设计与参照调研
- **V1**：核心功能/实验脚本与可视化原型实现
- **V2**：自动化单测/12种子基准实验、图表检查与独立评审
- **V3**：响应独立评审 Minor 建议：将交互界面预设按钮参数与验证脚本严格对齐为 (a=1.4, b=0.3) 与 (a=1.7, b=0.5)，复验 3 组预设 Lyapunov 指数一致。

## 权威参照（≥ 3）

- [Lozi, R. (1978) Un attracteur étrange (?) du type attracteur de Hénon — Journal de Physique Colloques](https://hal.science/jpa-00217993)
- [Misiurewicz, M. (1980) Strange attractors for the Lozi mappings — Annals of the NY Academy of Sciences](https://nyaspubs.onlinelibrary.wiley.com/doi/10.1111/j.1749-6632.1980.tb29689.x)
- [Sprott, J. C. — Chaos and Time-Series Analysis (Lozi Map)](https://sprott.physics.wisc.edu/chaos/)
