# Rössler 奇异吸引子与倍周期分岔交互实验室

- **项目 ID**：`rossler-strange-attractor-lab--gem17d2--p09`
- **批次**：`20261230-gem-17d2`（槽位 `P09`）
- **类别**：`D` — 非线性动力学与科学可视化
- **入口文件**：`index.html`
- **独立评审数**：1 名
## 项目简介

四阶 Runge-Kutta（RK4）实时积分 Rössler 三维非线性动力系统，支持调节参数 c 观察 Period-1（c=2.5）→ Period-2（c=3.5）→ Period-4（c=4.1）→ 奇异吸引子混沌（c=5.7）并附带独立 Python 数值验证脚本。

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：独立评审 #3（MINOR）：建议 verify_rossler.py 在 x=0 Poincaré 截面处采用线性插值、将步长对齐前端 dt=0.02、覆盖 c=3.5（Period-2）与 c=4.1（Period-4），并在前端增加 Number.isFinite 守卫。
- **V3（修复复验）**：在 verify_rossler.py 实现 x=0 线性插值、对齐 dt=0.02 并实测通过 Period-1（spread=0.000202）、Period-2（2 簇）、Period-4（4 簇）与 Chaos（max_div=22.935）；前端补充有限值守卫。

## 真实权威参照

- [Otto E. Rössler (1976) — An Equation for Continuous Chaos (Physics Letters A)](https://www.sciencedirect.com/science/article/abs/pii/0375960176901018)
- [Steven H. Strogatz (2015) — Nonlinear Dynamics and Chaos (2nd ed.)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos)
- [Scholarpedia — Rössler Attractor](http://www.scholarpedia.org/article/Rossler_attractor)
