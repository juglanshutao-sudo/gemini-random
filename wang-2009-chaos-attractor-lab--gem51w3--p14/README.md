# Wang-Sun (2009) 二次非线性三维混沌吸引子实验室

- **批次 / 槽位**：`20261231-gem-51w3` / `P14`
- **类别**：A · 交互可视化与数学几何 / 混沌动力学
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`index.html`

## 简介
交互式 RK4 积分模拟 Wang-Sun (2009) 三维二次非线性混沌系统 ẋ=x-yz, ẏ=-ay+xz, ż=-bz+xy（a=4.0, ∇·F=1-a-b），配套 Python Benettin 切空间验证器实测 b∈{0.55,0.60,0.65} 下 λ₁=0.1453/0.2305/0.0714 且 maxR<11。

## V3 独立评审修复与复验
核验 RK4 方程、耗散率与 Benettin λ₁ 正混沌区间及有界性。

## 权威参照
- [Wang & Sun (2009) — A 3-D chaotic system with only one equilibrium, Int. J. Bifurcation and Chaos](https://doi.org/10.1142/S0218127409024992)
- [Benettin et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
- [Sprott — Elegant Chaos: Algebraically Simple Chaotic Flows](https://doi.org/10.1142/7183)
