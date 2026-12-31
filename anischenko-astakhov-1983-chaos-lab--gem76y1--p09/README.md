# Anishchenko–Astakhov (1983) 惯性自激混沌振子交互实验室

- **批次与槽位**：`20270101-gem-76y1` / `P09`
- **类别**：D（非线性动力学与混沌仿真）
- **状态**：已完成（V0–V3）
- **独立评审数**：1
## 项目概述

Anishchenko–Astakhov (1983) 惯性非线性混沌振子（ẋ=mx+y-xz, ẏ=-x, ż=-gz+gI(x)x²）交互 3D 相轨仿真器，配套 RK4 + Benettin 最大 Lyapunov 指数验证脚本。

## 验证与复验结果

verify_anishchenko.py 通过：g=0.50, m∈{1.15,1.20,1.25} 下 λ₁=+0.04775 / +0.02938 / +0.03395，轨迹有界（maxR < 7.7）。

## V3 独立评审修复记录

响应独立评审 minor 建议：在 Benettin 重归一化步骤增加 d > 0.0 除零防卫并复验通过。

## 权威参照（≥3）

- [Anishchenko, V. S. & Astakhov, V. V. (1983) Bifurcation phenomena in an autostochastic oscillator — Sov. Phys. Tech. Phys.](https://ui.adsabs.harvard.edu/abs/1983SPTP...28.1326A)
- [Sprott, J. C. (2010) Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://sprott.physics.wisc.edu/chaostsa/)
- [Benettin, G. et al. (1980) Lyapunov Characteristic Exponents for Smooth Dynamical Systems — Meccanica](https://link.springer.com/article/10.1007/BF02128236)
