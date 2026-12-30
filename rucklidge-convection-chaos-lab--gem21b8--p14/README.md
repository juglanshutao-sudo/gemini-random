# Rucklidge 双对流磁流体混沌吸引子三维 RK4 实验室

- **项目 ID**：`rucklidge-convection-chaos-lab--gem21b8--p14`
- **所属批次**：`20261230-gem-21b8`（槽位 `P14`）
- **分类**：F — 混沌动力系统与科学计算
- **定位与评审**：标准独立研发项目（1 名独立评审）
- **入口文件**：`index.html`

## 项目简介

Rucklidge 对流混沌系统（dx/dt=-κx+λy-yz, dy/dt=x, dz/dt=-z+y²）交互式三维 RK4 相空间实验室，支持 (κ, λ) 双参数调节、双轨微扰混沌分离监测及多视角投影切换。

## 运行与验证

在浏览器打开 `index.html` 交互探索，或运行 `python3 verify_rucklidge.py` 复验数值轨线。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #3 对全部 286 组 (κ, λ) 参数网格执行 RK4 稳定性扫描，确认 0 数值发散（global_max_r=25.49；经典 κ=2.0, λ=6.7 下 max_radius=17.8321, chaos_max_div=15.7704），前后端方程完全一致，Node.js 语法校验 PASS。
- **V3**：保持经 286 组参数网格验证的 RK4 引擎与 verify_rucklidge.py 验证脚本，完成元数据与目录归档。

## 权威参照

- [A. M. Rucklidge (1992) — Chaos in models of double convection (Journal of Fluid Mechanics 237)](https://www.cambridge.org/core/journals/journal-of-fluid-mechanics/article/chaos-in-models-of-double-convection/)
- [J. C. Sprott — Chaos and Time-Series Analysis](https://sprott.physics.wisc.edu/chaostsa/)
- [Steven H. Strogatz — Nonlinear Dynamics and Chaos](https://en.wikipedia.org/wiki/Nonlinear_Dynamics_and_Chaos)
