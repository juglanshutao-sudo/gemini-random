# Qi (2008) 四翼混沌吸引子 (Four-Wing Chaotic System) 3D 交互仿真实验室

- **项目编号**：`qi-2008-four-wing-chaos-lab--gem78a3--p14`
- **所属批次**：`20270101-gem-78a3`（P14）
- **类别**：D · 非线性动力学与科学仿真
- **当前阶段**：V3（已完成）
- **独立评审人数**：1

## 项目简介

基于 Qi et al. (2008) 三维三次交叉项四翼混沌系统（dx=a(y-x)+yz, dy=cx+dy-xz, dz=xy-bz）的 3D 交互旋转轨迹实验室与 Python RK4 最大 Lyapunov 指数验证脚本（verify_qi2008.py），实测 c=75/80/90 下最大 Lyapunov 指数均为强正值（+3.58026 / +3.76999 / +5.07705）。

## V3 评审修复与复验记录

独立评审复跑 `verify_qi2008.py` 确认 c=75/80/90 最大 Lyapunov 指数（+3.58026 / +3.76999 / +5.07705）及 3D 投影渲染正常，完成 V3 归档。

## 权威参照

- [Qi, G. et al. (2008) A four-wing chaotic attractor generated from a new 3-D quadratic autonomous system — Chaos, Solitons & Fractals](https://www.sciencedirect.com/science/article/pii/S0960077907001683)
- [Sprott, J. C. — Elegant Chaos: Algebraically Simple Chaotic Flows (World Scientific)](https://sprott.physics.wisc.edu/chaostsa/)
- [Wolf, A. et al. (1985) Determining Lyapunov exponents from a time series — Physica D](https://www.sciencedirect.com/science/article/pii/0167278985900119)
