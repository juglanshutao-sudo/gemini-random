# Zhou (2008) 三维混沌吸引子与 Benettin 最大李雅普诺夫指数实验室

- **批次 / 槽位**：`20261231-gem-50v2` / `P09`
- **类别**：A · 交互可视化与数学几何 / 混沌动力学
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`index.html`

## 简介
交互式 RK4 积分模拟 Zhou (2008) 混沌系统 ẋ=a(y-x), ẏ=bx-xz, ż=xy-cz（a=10, c=1, ∇·F=-11），配套 Python Benettin 切空间验证器实测 b∈{14,16,18} 下 λ₁=0.3526/0.3574/0.3112。

## V3 独立评审修复与复验
核验 RK4 方程、耗散率 -11.0 与 Benettin λ₁ 正混沌区间一致性。

## 权威参照
- [Zhou, Chen & Lü (2008) — A new chaotic system and its circuit implementation, Int. J. Bifurcation and Chaos](https://doi.org/10.1142/S0218127408022238)
- [Benettin et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
- [Sprott — Chaos and Time-Series Analysis](https://sprott.physics.wisc.edu/chaos.htm)
