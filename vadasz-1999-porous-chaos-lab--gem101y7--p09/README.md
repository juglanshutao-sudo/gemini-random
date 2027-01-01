# Vadasz (1999) 多孔介质热对流三维混沌与 Benettin Lyapunov 实验室

- **项目 ID**：`vadasz-1999-porous-chaos-lab--gem101y7--p09`
- **批次 / 槽位**：`20270102-gem-101y7` / `P09`
- **分类**：A · 数学几何与动力学可视化
- **入口文件**：`index.html`
- **独立评审人数**：1 名

## 项目简介

Vadasz (1999) 多孔介质热对流混沌系统 RK4 交互相图与 Benettin 最大 Lyapunov 指数验证脚本（R=22/25/30 实测 λ1 = +0.59732 / +0.64783 / +0.78286，轨迹有界 maxR ≤ 4.136）。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 1 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：采纳独立评审意见，在 verify_vadasz.py 的 Benettin 重正化循环中加入 d <= 1e-30 与非有限态数值守卫并复验三组参数全通。

## 权威参照（≥3）

- [Vadasz, P. & Olek, S. (1999): Weak Turbulence and Chaos for Low Prandtl Number Gravity Driven Convection in Porous Media (Transport in Porous Media)](https://doi.org/10.1023/A:1006522018375)
- [Benettin, G. et al. (1980): Lyapunov Characteristic Exponents for Smooth Dynamical Systems (Meccanica)](https://doi.org/10.1007/BF02128236)
- [Sprott, J. C. (2010): Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaostsa/)
