# Qi（2005）三维三次交叉项混沌吸引子动力学实验室

- **项目编号**：`qi-2005-chaos-attractor-lab--gem49u1--p09`（批次 `20261231-gem-49u1` · 槽位 `P09`）
- **类别**：A · 交互可视化与数学几何 / 混沌动力学
- **入口文件**：`index.html`
- **当前状态**：已完成（V3） · 独立评审数：1

## 简介
交互式仿真 Qi 等人（2005）含三重交叉非线性项的四翼混沌系统（dx=a(y-x)+yz, dy=cx-y-xz, dz=xy-bz），配套 verify_qi_2005.py 实测 Benettin 最大 Lyapunov 指数 λ₁。

## V3 评审修复与验证记录
实跑 verify_qi_2005.py 核验 c=75/80/85 下 λ₁ 分别为 3.5727 / 3.7205 / 4.6137，耗散率 -(a+1+b)=-38.6667，JS 与 Python RK4 完全一致。

## 权威参照
- [Qi, Chen, Du, Chen & Yuan (2005) — Analysis of a new chaotic system, Physica A 352](https://doi.org/10.1016/j.physa.2004.12.040)
- [Benettin et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
- [Sprott — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaostsa/)
