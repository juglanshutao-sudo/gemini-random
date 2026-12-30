# Sprott Case B 极简五项三维混沌吸引子 RK4 实验室

- **项目编号**：`sprott-b-minimal-chaos-attractor-lab--gem20a7--p09`（Batch `20261230-gem-20a7` / `P09`）
- **类别**：`F` — 数值物理与动力系统
- **入口文件**：`index.html`
- **当前状态**：`已完成`（`V3`）

## 简介

基于 RK4 积分的 Sprott Case B 极简混沌吸引子（dx=yz, dy=x-y, dz=c-xy）3D 交互实验室，支持参数 c 与步数调节、双初值蝴蝶效应对比及配套 Python 有界性与混沌发散验证脚本。

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：独立评审 #3 全滑块范围扫描（c∈[0.80,1.30] 步长 0.02, 9000 步）确认 0 发散、max_r=7.2215、全局混沌发散 min(max_div)=5.6481，恒定散度 div(F)=-1 精确无误，verify_sprott_b.py 与 Node 语法校验均 PASS。
- **V3**：保留经全参数网格验证的 RK4 数值积分器与双轨发散可视化，完成归档。

## 参考资料

- [J. C. Sprott (1994) — Some simple chaotic flows (Physical Review E 50, R647)](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [J. C. Sprott — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/eligchaos.htm)
- [Hairer, Nørsett & Wanner — Solving Ordinary Differential Equations I](https://link.springer.com/book/10.1007/978-3-540-78862-1)
