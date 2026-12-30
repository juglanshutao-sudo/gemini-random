# Halvorsen 循环对称三维混沌吸引子与 C3 对称实验室

- **项目 ID**：`halvorsen-cyclic-attractor-lab--gem18e5--p09`
- **所属批次**：`20261230-gem-18e5`（槽位 `P09`）
- **类别**：`F` — 数值物理与动力系统
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`

## 项目简介

基于 RK4 积分的 Halvorsen 循环对称混沌系统（dx/dt=-ax-4y-4z-y² 等）交互可视化实验室，支持参数 a 调节、双初值蝴蝶效应对比、C3 旋转对称投影及配套 Python 数值核验脚本。

## 使用与验证

在浏览器中打开 `index.html` 交互观察；运行 `python3 verify_halvorsen.py` 执行 RK4 有界性、混沌发散与 C3 对称性数值验证。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #3（MAJOR）：实测 Halvorsen 系统在滑块下限 a=1.20 时约第 10,415 步发生有限时间逃逸发散；且前端仅检查 x 是否有限而未检查完整三维范数。
- **V3**：将参数 a 滑块安全下限收紧至 min="1.24"，前端加入 3D 范数发散拦截守卫，并在 verify_halvorsen.py 新增全滑块范围扫描核验；复测 PASS（max_radius=15.749, chaos_max_div=21.128, c3_symmetric=true, slider_range_bounded=true）。

## 权威参照（≥3）

- [J. C. Sprott (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/eligchaos.htm)
- [Halvorsen Attractor — Dynamic Systems & Cyclic Symmetry Reference](https://www.dynamicmath.xyz/strange-attractors/)
- [Hairer, Nørsett & Wanner — Solving Ordinary Differential Equations I (RK4)](https://link.springer.com/book/10.1007/978-3-540-78862-1)
