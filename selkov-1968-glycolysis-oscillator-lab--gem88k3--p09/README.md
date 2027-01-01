# Sel'kov (1968) 糖酵解振荡器与双 Hopf 分岔相平面实验室

- **项目编号**：`selkov-1968-glycolysis-oscillator-lab--gem88k3--p09`
- **所属批次**：`20270101-gem-88k3` (`P09`)
- **类别**：E — 科学计算与非线性动力学仿真实验室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目摘要

基于经典 Sel'kov (1968) 无量纲生物化学 ODE（dx/dt=-x+ay+x²y, dy/dt=b-ay-x²y）的交互式相平面与零倾线实验室，通过 RK4 数值积分（T=160, steps=8000）实时展示低通量稳定焦点（b=0.30, tr=-0.11118, Δx=0.00023）、超临界 Hopf 极限环振荡（b=0.60, tr=+0.19636, Δx=1.27231）与高通量稳定焦点（b=0.90, tr=-0.06978, Δx=0.00937）的双分岔相变。

## 迭代记录（V0—V3）

- **V0**：完成历史 1,392 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成可运行核心实现、自动化自测脚本（及探索实验 12 种子对照基准与可视化图表）。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据独立评审意见完成 V3 修复：将前端 RK4 积分总时长由 T=50 延长至 T=160（8000 步）并取末段 25% 计算稳态振幅，使弱阻尼高通量参数 b=0.90 稳态振幅收敛至 Δx=0.00937，与 verify_selkov.py 严格一致。

## 权威参考（≥3）

- [Sel'kov, E. E. (1968) — Self-Oscillations in Glycolysis 1. A Simple Kinetic Model, European Journal of Biochemistry 4(1): 79-86](https://doi.org/10.1111/j.1432-1033.1968.tb00175.x)
- [Strogatz, S. H. (2015) — Nonlinear Dynamics and Chaos (2nd Ed., Section 7.3: Glycolysis), Westview Press](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
- [Murray, J. D. (2002) — Mathematical Biology I: An Introduction (3rd Ed.), Springer](https://doi.org/10.1007/b98868)
