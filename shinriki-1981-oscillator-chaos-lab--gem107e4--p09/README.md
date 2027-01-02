# Shinriki-Yamamoto-Mori (1981) 改进自治电路混沌振荡器实验室

- **项目 ID**：`shinriki-1981-oscillator-chaos-lab--gem107e4--p09`
- **批次 / 槽位**：`20270102-gem-107e4` / `P09`
- **类别**：`A`（数学几何与动力学可视化）
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

经典 Shinriki-Yamamoto-Mori (1981) 三维非线性二极管混沌电路的 RK4 实时相空间可视化工作室，附带 `verify_shinriki.py` Benettin 最大李雅普诺夫指数验证（μ=2.25/2.30/2.35 时 λ₁=+0.20910/+0.32149/+0.42473）。

## 迭代记录（V0–V3）

- **V0**：完成全历史 1,696 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并通过初始单元测试/实验运行。
- **V2**：完成 1 名独立只读子智能体深度评审。
- **V3**：应用 Reviewer-B 建议：为 `verify_shinriki.py` 增加 `d <= 0` 除零保护；3 组混沌参数复验 λ₁ 全为正且轨道有界（maxR < 9.1）。

## 权威参照（References）

- [Shinriki, Yamamoto & Mori (1981): Multimode oscillations in a modified van der Pol oscillator containing a positive nonlinear conductance (Proc. IEEE)](https://doi.org/10.1109/PROC.1981.11978)
- [Sprott (2010): Elegant Chaos — Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaostsa/)
- [Benettin et al. (1980): Lyapunov characteristic exponents for smooth dynamical systems](https://doi.org/10.1007/BF02128236)
