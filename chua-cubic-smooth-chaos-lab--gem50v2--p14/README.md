# 光滑三次蔡氏电路 (Smooth Cubic Chua) 双涡卷混沌吸引子实验室

- **批次 / 槽位**：`20261231-gem-50v2` / `P14`
- **类别**：A · 交互可视化与数学几何 / 混沌动力学
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`index.html`

## 简介
交互式三维 RK4 模拟光滑三次非线性蔡氏电路 ẋ=α(y-(x³/16-x/6)), ẏ=x-y+z, ż=-βy（β=14.87），配套 Python Benettin 切空间验证器实测 α∈{9.5,10.0,10.5} 下 λ₁=0.3314/0.3128/0.3719。

## V3 独立评审修复与复验
核验三次非线性方程、RK4 三维投影与 Benettin λ₁ 正混沌区间一致性。

## 权威参照
- [Huang, Pivka, Wu & Franz (1996) — Chua's Equation with Cubic Nonlinearity, Int. J. Bifurcation and Chaos](https://doi.org/10.1142/S0218127496001636)
- [Chua (1994) — Chua's Circuit: An Overview Ten Years Later, J. Circuits, Systems and Computers](https://doi.org/10.1142/S0218126694000090)
- [Benettin et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
