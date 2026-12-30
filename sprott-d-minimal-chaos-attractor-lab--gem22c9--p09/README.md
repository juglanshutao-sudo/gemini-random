# Sprott Case D 极简三维混沌吸引子 RK4 实验室

- **项目 ID**：`sprott-d-minimal-chaos-attractor-lab--gem22c9--p09`
- **所属批次**：`20261230-gem-22c9`（槽位 `P09`）
- **分类**：F — 混沌动力系统与科学计算
- **定位与评审**：标准独立研发项目（1 名独立评审）
- **入口文件**：`index.html`

## 项目简介

Sprott Case D 极简三维二次混沌系统（dx/dt=-y, dy/dt=x+z, dz/dt=xz+cy²，经典 c=3.0）交互式 RK4 相空间实验室，支持参数 c 连续扫描、3D 视角旋转与双轨蝴蝶效应分离监测。

## 运行与验证

在浏览器打开 `index.html` 交互探索，或运行 `python3 verify_sprott_d.py` 复验数值轨线。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #3 对全部 21 组滑块参数 c∈[2.4, 3.4] 执行独立 RK4 扫描，确认 0/21 数值发散（max_r∈[4.6432, 6.5479]，经典 c=3.0 时 max_radius=5.9112, chaos_max_div=5.2283），前后端方程与步长完全一致。
- **V3**：保持经全参数区间数值验证的 RK4 引擎与 verify_sprott_d.py 验证脚本，完成元数据与目录归档。

## 权威参照

- [J. C. Sprott (1994) — Some simple chaotic flows (Physical Review E 50, R647)](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [J. C. Sprott — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/eligchaos.htm)
- [Steven H. Strogatz — Nonlinear Dynamics and Chaos](https://en.wikipedia.org/wiki/Nonlinear_Dynamics_and_Chaos)
