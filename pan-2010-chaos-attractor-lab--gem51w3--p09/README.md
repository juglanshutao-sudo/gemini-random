# Pan-Xu-Zhou (2010) 三维混沌吸引子与 Benettin λ₁ 实验室

- **批次 / 槽位**：`20261231-gem-51w3` / `P09`
- **类别**：A · 交互可视化与数学几何 / 混沌动力学
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`index.html`

## 简介
交互式 RK4 积分模拟 Pan-Xu-Zhou (2010) 三维混沌系统 ẋ=a(y-x), ẏ=cx-xz, ż=xy-bz（a=10, b=8/3, ∇·F=-12.67），经 Benettin 切空间验证在 c∈[18,28] 呈强正混沌（λ₁=0.7315..0.9947）且轨线有界。

## V3 独立评审修复与复验
统一验证脚本默认参数 c=24.0 与网页混沌区间 [18,28]，实测 c∈{18,24,28} 均满足 λ₁>0.73 且 maxR<53。

## 权威参照
- [Pan, Xu & Zhou (2010) — Controlling a novel chaotic attractor using linear feedback, Nonlinear Dynamics](https://doi.org/10.1007/s11071-009-9591-x)
- [Benettin et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
- [Sprott — Chaos and Time-Series Analysis](https://sprott.physics.wisc.edu/chaos.htm)
